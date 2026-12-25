from typing import List, Dict, Optional
from app.rag.retriever import Retriever
from app.services.ai_provider import AIProvider, ChatMessage

class RAGService:
    def __init__(self, provider: AIProvider):
        self.provider = provider
        self.retriever = Retriever()

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        # Simple query analysis for filtering
        filter_crop = None
        if "गेहूँ" in message or "wheat" in message.lower():
            filter_crop = "wheat"
        elif "धान" in message or "rice" in message.lower() or "paddy" in message.lower():
            filter_crop = "rice"

        filter_region = None
        if "पश्चिमी" in message or "western" in message.lower():
            filter_region = "WesternUP"
        elif "पूर्वी" in message or "eastern" in message.lower():
            filter_region = "EasternUP"

        if filter_crop is not None or filter_region is not None:
            evidence = self.retriever.search(
                message,
                filter_crop=filter_crop,
                filter_region=filter_region,
            )
        else:
            evidence = self.retriever.search(message)

        evidence = [
            item for item in evidence
            if isinstance(item.get("metadata"), dict)
            and str(item["metadata"].get("text", "")).strip()
        ]
        if not evidence:
            return {
                "response": "क्षमा करें, मुझे इस प्रश्न के लिए विश्वसनीय कृषि जानकारी नहीं मिली।",
                "sources": []
            }

        context_str = "\n".join([
            f"Source: {e['metadata'].get('title', e['metadata'].get('source', 'उपलब्ध स्रोत'))}\n"
            f"Page: {e['metadata'].get('page', 'अज्ञात')}\n"
            f"Content: {e['metadata']['text']}"
            for e in evidence
        ])

        regional_provenance_missing = bool(
            filter_region and any(e.get("region_filter_applied") is False for e in evidence)
        )
        regional_note = (
            "\nनोट: उपलब्ध प्रमाण सामान्य स्रोतों से हैं; क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है, इसलिए इन्हें क्षेत्र-विशेष प्रमाण न बताएं।"
            if regional_provenance_missing
            else ""
        )

        system_prompt = f"""
        आप RAMU हैं, उत्तर प्रदेश के किसानों के लिए कृषि सहायक।
        किसान का सवाल हिंदी में हो तो उसका उत्तर हमेशा सरल, प्राकृतिक देवनागरी हिंदी में दें।
        केवल नीचे दिए गए प्रमाणों के आधार पर उत्तर दें। प्रमाण में जानकारी न हो तो स्पष्ट करें कि विश्वसनीय स्रोत उपलब्ध नहीं है।
        अनावश्यक अंग्रेज़ी शब्द न दें और कोई तथ्य, शीर्षक या स्रोत न बनाएं।{regional_note}

        प्रमाण:
        {context_str}
        """

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=f"पिछली बातचीत:\n{context}\n\nकिसान का सवाल:\n{message}")
        ]

        response = await self.provider.generate_response(messages)

        return {
            "response": response,
            "sources": [e["metadata"] for e in evidence]
        }
