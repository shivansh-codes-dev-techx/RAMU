import logging
from typing import Dict, Any, Optional
from app.core.config import get_settings
from app.services.ai_provider import ProviderError

logger = logging.getLogger(__name__)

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
