import logging
import re
from collections import Counter
from typing import Dict, Any, Optional
from app.core.config import get_settings
from app.services.ai_provider import ProviderError

logger = logging.getLogger(__name__)

# These are deliberately broad semantic anchors, not an allow-list.  They make
# the validator reject Devanagari-shaped noise while allowing new crop names,
# local terms, and machine names to pass when the sentence is coherent.
_FARMER_MEANING_ANCHORS = (
    "कृषि", "खेती", "किसान", "फसल", "खेत", "मिट्टी", "मृदा", "नमी", "पानी", "सिंचाई",
    "बारिश", "मौसम", "गेहूँ", "गेहूं", "धान", "चावल", "सरसों", "चना", "मक्का", "आलू",
    "बुवाई", "बोआई", "रोपाई", "किस्म", "बीज", "उर्वरक", "खाद", "रोग", "बीमारी", "कीट",
    "पत्ती", "जड़", "उपज", "अवशेष", "पराली", "कम्पोस्ट", "मल्च", "मशीन", "सीडर",
    "सलाह", "उपाय", "जानकारी", "समस्या", "समय", "दिन", "लाभ", "सावधानी", "तरीका",
)
_HINDI_FUNCTION_WORDS = {
    "का", "की", "के", "में", "से", "पर", "और", "या", "तो", "ही", "भी", "यह", "वह",
    "इस", "उस", "एक", "को", "लिए", "करें", "करना", "करें", "होना", "होती", "होते",
    "होता", "चाहिए", "रखें", "देखें", "बताएं", "दें", "लेकर", "बाद", "पहले", "यदि",
    "क्योंकि", "लेकिन", "तथा", "अधिक", "कम", "सही", "उचित", "संभव", "आवश्यक",
}

class Agent:
    def __init__(self, provider, retriever):
        self.provider = provider
        self.retriever = retriever

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        raise NotImplementedError("Subclasses must implement get_response")

    async def generate_safely(self, messages, max_tokens: Optional[int] = None):
        resolved_max_tokens = (
            max_tokens
            if max_tokens is not None
            else get_settings().AI_RESPONSE_MAX_TOKENS
        )
        try:
            response = await self.provider.generate_response(messages, max_tokens=resolved_max_tokens)
            if isinstance(response, str) and response.strip():
                return response.strip()
        except (ProviderError, RuntimeError) as exc:
            logger.warning(
                "agent_generation_failed",
                extra={"agent": type(self).__name__, "failure_category": type(exc).__name__},
            )
        return None

    async def generate_direct(self, messages, max_tokens: Optional[int] = None):
        """Return the single provider response unchanged; never regenerate or rewrite it."""
        resolved_max_tokens = (
            max_tokens
            if max_tokens is not None
            else get_settings().AI_RESPONSE_MAX_TOKENS
        )
        try:
            response = await self.provider.generate_response(messages, max_tokens=resolved_max_tokens)
            if isinstance(response, str) and response.strip():
                return response
        except (ProviderError, RuntimeError) as exc:
            logger.warning(
                "agent_generation_failed",
                extra={"agent": type(self).__name__, "failure_category": type(exc).__name__},
            )
        return None

    @classmethod
    def valid_farmer_hindi(cls, response: str, evidence_text: str = "") -> bool:
        """Reject provider output that is unsafe to show directly to a farmer."""
        text = str(response or "").strip()
        if len(text) < 12 or not cls.is_mostly_hindi(text, min_ratio=0.62):
            return False
        letters = [char for char in text if char.isalpha()]
        if not letters:
            return False
        unsupported = sum(
            1 for char in letters
            if not ("\u0900" <= char <= "\u097f" or "a" <= char.lower() <= "z")
        )
        if unsupported / len(letters) > 0.03:
            return False
        latin = sum(1 for char in letters if "a" <= char.lower() <= "z")
        if latin / len(letters) > 0.35:
            return False
        if re.search(r"(.)\1{5,}", text):
            return False
        words = re.findall(r"[\w\u0900-\u097f]+", text.lower())
        if len(words) >= 10 and len(set(words)) / len(words) < 0.45:
            return False
        if len(words) >= 4 and len(set(words)) / len(words) < 0.5:
            return False
        if len(words) >= 10 and Counter(words).most_common(1)[0][1] / len(words) > 0.35:
            return False
        if not cls._has_meaningful_hindi_content(words, text, evidence_text):
            return False
        # Do not let a model copy a long English evidence chunk into the answer.
        normalized_response = " ".join(text.lower().split())
        normalized_evidence = " ".join(str(evidence_text or "").lower().split())
        if len(normalized_evidence) >= 120:
            for start in range(0, max(1, len(normalized_evidence) - 119), 80):
                if normalized_evidence[start:start + 120] in normalized_response:
                    return False
        return True

    @classmethod
    def _has_meaningful_hindi_content(cls, words, response_text: str, evidence_text: str) -> bool:
        """Require semantic anchors and a small amount of Hindi sentence structure."""
        lowered = response_text.lower()
        anchor_count = sum(1 for term in _FARMER_MEANING_ANCHORS if term in lowered)
        function_count = sum(1 for word in words if word in _HINDI_FUNCTION_WORDS)
        if anchor_count >= 2:
            return True
        if anchor_count == 1 and function_count >= 2:
            return True

        # A legitimate answer may use a synonym not in the anchor list, but it
        # should still share at least one substantial word with its evidence.
        evidence_words = {
            word for word in re.findall(r"[\w\u0900-\u097f]+", str(evidence_text or "").lower())
            if len(word) >= 3
        }
        response_words = {word for word in words if len(word) >= 3}
        if response_words & evidence_words and function_count >= 1:
            return True
        return False

    async def generate_hindi_safely(
        self,
        messages,
        retry_messages=None,
        evidence_text: str = "",
        max_tokens: Optional[int] = None,
    ):
        """Generate at most twice, returning only validated farmer-facing Hindi."""
        response = await self.generate_safely(messages, max_tokens=max_tokens)
        if self.valid_farmer_hindi(response, evidence_text=evidence_text):
            return response
        if retry_messages is None:
            retry_messages = messages
        retry_response = await self.generate_safely(retry_messages, max_tokens=max_tokens)
        if self.valid_farmer_hindi(retry_response, evidence_text=evidence_text):
            return retry_response
        return None

    @staticmethod
    def is_mostly_hindi(text: str, min_ratio: float = 0.6) -> bool:
        """True when most letters are Devanagari (rejects English echoes / untranslated output)."""
        letters = [c for c in str(text or "") if c.isalpha()]
        if not letters:
            return False
        devanagari = sum(1 for c in letters if "\u0900" <= c <= "\u097f")
        return devanagari / len(letters) >= min_ratio

    def structured_response(self, domain: str, response: str, sources=None, status: str = "ok", data=None):
        return {
            "domain": domain,
            "status": status,
            "response": response,
            "sources": sources or [],
            "data": data or {},
        }
