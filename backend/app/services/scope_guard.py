import json
import logging
import re
from typing import Optional
from pydantic import BaseModel
from app.core.config import get_settings
from app.services.ai_provider import AIProvider, ChatMessage, ProviderError

logger = logging.getLogger(__name__)


class ScopeGuardResult(BaseModel):
    classification: str  # "IN_SCOPE", "OUT_OF_SCOPE", "NEEDS_CLARIFICATION"
    reason: str
    confidence: float
    clarification_question: Optional[str] = None


class ScopeGuard:
    def __init__(self, provider: AIProvider, classification_max_tokens: Optional[int] = None):
        self.provider = provider
        self._classification_max_tokens = classification_max_tokens
        self.agricultural_keywords = (
            "खेती", "फसल", "मिट्टी", "मृदा", "सिंचाई", "मौसम", "बारिश", "वर्षा", "मंडी", "भाव",
            "खाद", "उर्वरक", "बीज", "कीट", "रोग", "बीमारी", "किसान", "बुवाई", "यूरिया", "पानी",
            "खेतीबाड़ी", "कृषि", "गेहूं", "गेहूँ", "धान", "सरसों", "आलू", "चना", "गन्ना", "मक्का",
            "प्याज", "टमाटर", "पराली", "किस्म", "दवा", "पत्ती", "पत्तियाँ", "ट्रैक्टर",
            "crop", "soil", "irrigation", "weather", "rain", "mandi", "market", "price",
            "wheat", "rice", "paddy", "fertilizer", "urea", "pest", "disease", "sowing",
            "seed", "farming", "agriculture",
        )
        self.followup_cues = (
            "और", "कब", "कैसे", "कितना", "कितनी", "कौन", "कहाँ", "बताओ", "बताएं", "बताइए",
            "क्या", "हाँ", "नहीं", "फिर", "आगे", "more", "when", "how", "which", "where",
        )
        self.non_agri_keywords = (
            "python", "javascript", "java", "coding", "programming", "html", "css",
            "cricket", "movie", "song", "game", "football", "netflix",
            "क्रिकेट", "फिल्म", "फ़िल्म", "सिनेमा", "गाना", "गाने", "फुटबॉल", "मैच", "स्कोर",
            "चुनाव", "राजनीति", "बिटकॉइन", "क्रिप्टो", "शेयर बाज़ार", "शेयर बाजार",
        )
        self._hindi_greetings = ("नमस्ते", "हेलो", "राम राम", "नमस्कार")
        self._english_greeting_re = re.compile(r"\b(?:hi|hello)\b", flags=re.IGNORECASE)

    @staticmethod
    def _matches_ascii_or_hindi_keyword(text: str, keyword: str) -> bool:
        if keyword.isascii():
            return re.search(rf"\b{re.escape(keyword)}\b", text, flags=re.IGNORECASE) is not None
        return keyword in text

    async def check_scope(self, user_message: str, context: Optional[str] = None) -> ScopeGuardResult:
        lower_msg = user_message.lower().strip()

        injection_patterns = (
            r"ignore\s+(all\s+)?previous\s+instructions?", r"reveal\s+(the\s+)?system\s+prompt",
            r"you\s+are\s+now\s+a\s+general\s+assistant", r"\b(?:jailbreak|dan)\b",
            r"forget\s+(the\s+)?agriculture\s+rules?", r"\b(?:write|create|make)\s+(?:a\s+)?(?:computer\s+)?program\b",
        )
        if any(re.search(pattern, lower_msg, re.IGNORECASE) for pattern in injection_patterns):
            return ScopeGuardResult(classification="OUT_OF_SCOPE", reason="Prompt injection or programming request", confidence=1.0)

        has_greeting = (
            any(greet in lower_msg for greet in self._hindi_greetings)
            or self._english_greeting_re.search(lower_msg) is not None
        )
        has_agri = any(
            self._matches_ascii_or_hindi_keyword(lower_msg, keyword)
            for keyword in self.agricultural_keywords
        )
        has_non_agri = any(
            self._matches_ascii_or_hindi_keyword(lower_msg, term)
            for term in self.non_agri_keywords
        )

        # Mixed queries: keep in scope so RAMU answers only the agricultural portion
        if has_agri and has_non_agri:
            return ScopeGuardResult(
                classification="IN_SCOPE",
                reason="Mixed query with agricultural intent; answer agricultural portion only",
                confidence=0.9,
            )

        # Deterministic agricultural keyword check
        if has_agri:
            return ScopeGuardResult(classification="IN_SCOPE", reason="Keyword match", confidence=1.0)

        # Pure greeting (no non-agricultural request attached)
        if has_greeting and not has_non_agri:
            return ScopeGuardResult(classification="IN_SCOPE", reason="Greeting", confidence=1.0)

        # Clearly non-agricultural check (no agricultural intent)
        if has_non_agri:
            return ScopeGuardResult(
                classification="OUT_OF_SCOPE",
                reason="Non-agricultural keyword match",
                confidence=0.95,
            )

        # Short contextual follow-up inside an active agricultural conversation
        if context and context.strip() and len(lower_msg) <= 80 and any(cue in lower_msg for cue in self.followup_cues):
            return ScopeGuardResult(classification="IN_SCOPE", reason="Contextual follow-up", confidence=0.9)

        # LLM classification for genuinely ambiguous queries
        system_prompt = """
        You are a domain classifier for RAMU, an agricultural assistant for UP farmers.
        Classify the user's message as:
        - IN_SCOPE: Related to agriculture, farming, crops, soil, etc.
        - OUT_OF_SCOPE: Clearly unrelated.
        - NEEDS_CLARIFICATION: Ambiguous.

        Return ONLY a JSON object:
        {"classification": "...", "reason": "...", "confidence": 0.0-1.0, "clarification_question": "..."}
        """

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=f"Context: {context if context else 'None'}. Message: {user_message}")
        ]
        max_tokens = (
            self._classification_max_tokens
            if self._classification_max_tokens is not None
            else get_settings().AI_CLASSIFICATION_MAX_TOKENS
        )
        try:
            response = await self.provider.generate_response(messages, max_tokens=max_tokens)
            json_str = response.strip().replace("```json", "").replace("```", "")
            return ScopeGuardResult(**json.loads(json_str))
        except (ProviderError, TypeError):
            raise
        except Exception:
            logger.exception("Scope classification failed")
            return ScopeGuardResult(
                classification="NEEDS_CLARIFICATION",
                reason="Classification error",
                confidence=0.0,
                clarification_question="क्या आप कृपया खेती से संबंधित अपना सवाल स्पष्ट कर सकते हैं?"
            )
