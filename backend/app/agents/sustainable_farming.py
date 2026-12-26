import re
from datetime import datetime
from typing import Dict, Any, List, Optional
from app.agents.base import Agent
from app.services.district_names import find_district_in_text
from app.services.gov_context import RAIN_SOURCE, rainfall_history_text

class SustainableFarmingAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        # Identify crop/region if possible
        crop = self._extract_crop(message)
        if not crop and ("गेहूँ" in context or "wheat" in context.lower()):
            crop = "wheat"
        elif not crop and ("धान" in context or "rice" in context.lower() or "paddy" in context.lower()):
            crop = "rice"
        region = self._extract_region(message)

        # Retrieve evidence - Sustainable farming often cuts across crops but can be specific
        evidence = self.retriever.search(message, filter_crop=crop, filter_region=region)

        evidence = [
            item for item in evidence
            if isinstance(item.get("metadata"), dict)
            and str(item["metadata"].get("text", "")).strip()
        ]

        if not evidence:
            return self.structured_response(
                "sustainable_farming",
                "क्षमा करें, मुझे टिकाऊ खेती या मृदा स्वास्थ्य के लिए पर्याप्त जानकारी नहीं मिली। कृपया अपने KVK से संपर्क करें।",
                status="insufficient_evidence",
            )

        # Format context
        context_str = "\n".join([f"Source: {e['metadata'].get('title')}\nContent: {e['metadata']['text']}" for e in evidence])

        regional_provenance_missing = bool(
            region and any(item.get("region_filter_applied") is False for item in evidence)
        )
        regional_note = (
            "\n- उपलब्ध प्रमाण सामान्य स्रोतों से हैं; क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है, इसलिए इन्हें क्षेत्र-विशेष प्रमाण न बताएं।"
            if regional_provenance_missing
            else ""
        )

        system_prompt = f"""
        आप RAMU के टिकाऊ खेती विशेषज्ञ (Sustainable Farming Agent) हैं।
        किसान को फसल अवशेष प्रबंधन, मृदा स्वास्थ्य, और टिकाऊ कृषि पद्धतियों के बारे में जानकारी दें।
        - अवशेष जलाने (stubble burning) की सलाह कभी न दें।
        - केवल प्रमाणित अवशेष प्रबंधन और टिकाऊ विकल्पों का सुझाव दें।
        - उर्वरक या रसायनों की मात्रा का सुझाव न दें।
        - अनिश्चितता को स्पष्ट करें।
        - सरल हिंदी में उत्तर दें।{regional_note}

        प्रमाण:
        {context_str}
        """

        response = await self.generate_safely([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"फसल/क्षेत्र: {crop}/{region}\nसवाल: {message}"}
        ])
        if not response:
            return self.structured_response(
                "sustainable_farming",
                "AI सेवा उपलब्ध नहीं है। उपलब्ध स्रोतों की जाँच करें या KVK से संपर्क करें।",
                sources=[e["metadata"] for e in evidence],
                status="provider_unavailable",
            )
        sources = [e["metadata"] for e in evidence]
        if re.search(r"पानी|जल|सिंचाई|बारिश|वर्षा|water|irrigation", message, re.I):
            this_month = datetime.now().month
            dkey = find_district_in_text(message) or find_district_in_text(context)
            history = rainfall_history_text(dkey, [this_month, this_month % 12 + 1])
            if history:
                response = f"{response}\n\n{history}"
                sources.append(RAIN_SOURCE)
        return self.structured_response("sustainable_farming", response, sources=sources)

    def _extract_crop(self, message: str) -> Optional[str]:
        if "गेहूँ" in message or "wheat" in message.lower(): return "wheat"
        if "धान" in message or "rice" in message.lower(): return "rice"
        return None

    def _extract_region(self, message: str) -> Optional[str]:
        if "पश्चिमी" in message or "western" in message.lower(): return "WesternUP"
        if "पूर्वी" in message or "eastern" in message.lower(): return "EasternUP"
        return None
