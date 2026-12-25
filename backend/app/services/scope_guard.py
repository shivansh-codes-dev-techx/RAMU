import json
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.services.ai_provider import AIProvider, ChatMessage
from app.services.ai_provider import ProviderError

logger = logging.getLogger(__name__)

class ScopeGuardResult(BaseModel):
    classification: str  # "IN_SCOPE", "OUT_OF_SCOPE", "NEEDS_CLARIFICATION"
    reason: str
    confidence: float
    clarification_question: Optional[str] = None

class ScopeGuard:
    def __init__(self, provider: AIProvider):
        self.provider = provider
        self.agricultural_keywords = [
            "खेती", "फसल", "मिट्टी", "सिंचाई", "मौसम", "मंडी", "खाद", "बीज", "कीट", "रोग",
            "किसान", "बुवाई", "यूरिया", "पानी", "खेतीबाड़ी", "कृषि", "गेहूं", "धान", "ट्रैक्टर"
        ]

    async def check_scope(self, user_message: str, context: Optional[str] = None) -> ScopeGuardResult:
        # Greetings check
        if any(greet in user_message for greet in ["नमस्ते", "हेलो", "राम राम", "नमस्कार"]):
            return ScopeGuardResult(classification="IN_SCOPE", reason="Greeting", confidence=1.0)

        # Keyword match check
        if any(keyword in user_message for keyword in self.agricultural_keywords):
            return ScopeGuardResult(classification="IN_SCOPE", reason="Keyword match", confidence=1.0)

        # LLM classification
        system_prompt = """
        You are a domain classifier for RAMU, an agricultural assistant for UP farmers.
        Classify the user's message as:
        - IN_SCOPE: Related to agriculture, farming, crops, soil, etc.
        - OUT_OF_SCOPE: Clearly unrelated.
        - NEEDS_CLARIFICATION: Ambiguous.

        Return ONLY a JSON object:
        {"classification": "...", "reason": "...", "confidence": 0.0-1.0, "clarification_question": "..."}
        """

        try:
            response = await self.provider.generate_response([
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=f"Context: {context if context else 'None'}. Message: {user_message}")
            ])
            json_str = response.strip().replace("```json", "").replace("```", "")
            return ScopeGuardResult(**json.loads(json_str))
        except ProviderError:
            raise
        except Exception as exc:
            logger.exception("Scope classification failed")
            # Failure handling: If failure occurs, default to NEEDS_CLARIFICATION to be safe.
            return ScopeGuardResult(
                classification="NEEDS_CLARIFICATION",
                reason="Classification error",
                confidence=0.0,
                clarification_question="क्या आप कृपया खेती से संबंधित अपना सवाल स्पष्ट कर सकते हैं?"
            )
