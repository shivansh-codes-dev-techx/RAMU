from typing import Dict, Any, List, Optional
from app.agents.base import Agent

class CropHealthAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        # 1. Simple intent/symptom extraction
        # In a full system, this would be an LLM-based slot-filling
        crop = self._extract_crop(message)
        if not crop and ("गेहूँ" in context or "wheat" in context.lower()):
            crop = "wheat"
        elif not crop and ("धान" in context or "rice" in context.lower() or "paddy" in context.lower()):
            crop = "rice"
        symptoms = self._extract_symptoms(message)

        if not crop:
            return self.structured_response(
                "crop_health",
                "क्या आप बता सकते हैं कि यह समस्या किस फसल में है?",
                status="clarification",
            )

        if not symptoms:
            return self.structured_response(
                "crop_health",
                f"{crop} में कौन-कौन से लक्षण दिख रहे हैं? कृपया प्रभावित भाग, रंग बदलने और समय बताएं।",
                status="clarification",
            )

        # 2. Retrieve evidence
        evidence = self.retriever.search(message, filter_crop=crop)

        evidence = [
            item for item in evidence
            if isinstance(item.get("metadata"), dict)
            and str(item["metadata"].get("text", "")).strip()
        ]

        if not evidence:
            return self.structured_response(
                "crop_health",
                "क्षमा करें, मुझे इस समस्या के लिए कोई विश्वसनीय निदान जानकारी नहीं मिली। कृपया अपने नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।",
                status="insufficient_evidence",
            )

        # 3. Format response
        context_str = "\n".join([f"Source: {e['metadata'].get('title')}\nContent: {e['metadata']['text']}" for e in evidence])

        system_prompt = f"""
        आप RAMU के फसल स्वास्थ्य विशेषज्ञ (Crop Health Agent) हैं।
        किसान के लक्षणों के आधार पर संभावित कारणों (disease/pest/deficiency) को बताएं।
        - केवल दिए गए प्रमाणों का उपयोग करें।
        - निदान अनिश्चित होने पर कहें कि "संभावित कारण यह हो सकते हैं" और अधिक जानकारी के लिए KVK संपर्क करें।
        - किसी भी रासायनिक दवा की खुराक (dose) का सुझाव न दें।
        - सरल हिंदी में उत्तर दें।

        प्रमाण:
        {context_str}
        """

        response = await self.generate_safely([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"फसल: {crop}\nलक्षण: {symptoms}\nकिसान का सवाल: {message}"}
        ])
        if not response:
            return self.structured_response(
                "crop_health",
                "AI सेवा उपलब्ध नहीं है। अभी निदान न मानें और KVK/कृषि अधिकारी से जाँच करवाएँ।",
                sources=[e["metadata"] for e in evidence],
                status="provider_unavailable",
            )
        return self.structured_response("crop_health", response, sources=[e["metadata"] for e in evidence])

    def _extract_crop(self, message: str) -> Optional[str]:
        if "गेहूँ" in message or "wheat" in message.lower(): return "wheat"
        if "धान" in message or "rice" in message.lower(): return "rice"
        return None

    def _extract_symptoms(self, message: str) -> str:
        symptom_terms = (
            "पीला", "पीले", "पीली", "धब्ब", "मुरझ", "छेद", "कीट", "इल्ली",
            "pustule", "spot", "yellow", "wilt", "hole"
        )
        return message if any(term.lower() in message.lower() for term in symptom_terms) else ""
