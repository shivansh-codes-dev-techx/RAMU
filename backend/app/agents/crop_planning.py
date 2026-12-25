from typing import Dict, Any
from app.agents.base import Agent

class CropPlanningAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        combined = f"{message}\n{context}".lower()
        if not any(word in combined for word in ["गेहूँ", "गेहू", "धान", "wheat", "paddy", "rice"]):
            return self.structured_response(
                "crop_planning",
                "कौन-सी फसल के लिए योजना चाहिए और आपका जिला/मौसम/मिट्टी का प्रकार क्या है?",
                status="clarification",
            )
        # Simple query analysis for filtering (copied from RAGService)
        filter_crop = None
        if "गेहूँ" in combined or "wheat" in combined:
            filter_crop = "wheat"
        elif "धान" in combined or "rice" in combined or "paddy" in combined:
            filter_crop = "rice"

        filter_region = None
        if "पश्चिमी" in message or "western" in message.lower():
            filter_region = "WesternUP"
        elif "पूर्वी" in message or "eastern" in message.lower():
            filter_region = "EasternUP"

        evidence = self.retriever.search(message, filter_crop=filter_crop, filter_region=filter_region)

        evidence = [
            item for item in evidence
            if isinstance(item.get("metadata"), dict)
            and str(item["metadata"].get("text", "")).strip()
        ]

        if not evidence:
            return self.structured_response(
                "crop_planning",
                "क्षमा करें, मुझे इस प्रश्न के लिए विश्वसनीय कृषि जानकारी नहीं मिली।",
                status="insufficient_evidence",
            )

        context_str = "\n".join([
            f"Source: {e['metadata'].get('title', e['metadata'].get('source', 'उपलब्ध स्रोत'))}\n"
            f"Page: {e['metadata'].get('page', 'अज्ञात')}\n"
            f"Content: {e['metadata']['text']}"
            for e in evidence
        ])

        regional_provenance_missing = bool(
            filter_region and any(item.get("region_filter_applied") is False for item in evidence)
        )
        regional_note = (
            "\nनोट: उपलब्ध प्रमाण सामान्य स्रोतों से हैं; क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है, इसलिए इन्हें क्षेत्र-विशेष (जैसे पश्चिमी/पूर्वी यूपी) प्रमाण न बताएं।"
            if regional_provenance_missing
            else ""
        )

        system_prompt = f"""
        आप RAMU के फसल योजना विशेषज्ञ (Crop Planning Agent) हैं।
        किसान का सवाल हिंदी में हो तो उसका उत्तर हमेशा सरल, प्राकृतिक देवनागरी हिंदी में दें।
        केवल नीचे दिए गए प्रमाणों के आधार पर उत्तर दें।{regional_note}

        प्रमाण:
        {context_str}
        """

        response = await self.generate_safely([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"पिछली बातचीत:\n{context}\n\nकिसान का सवाल:\n{message}"}
        ])
        if not response:
            return self.structured_response(
                "crop_planning",
                "AI सेवा अभी उपलब्ध नहीं है। उपलब्ध स्रोतों की जाँच करें या थोड़ी देर बाद पुनः प्रयास करें।",
                sources=[e["metadata"] for e in evidence],
                status="provider_unavailable",
            )
        return self.structured_response(
            "crop_planning",
            response,
            sources=[e["metadata"] for e in evidence],
        )
