from datetime import datetime
import re
from typing import Dict, Any, Optional
from app.agents.base import Agent
from app.services.market_provider import MarketDataProvider

class MarketIntelligenceAgent(Agent):
    def __init__(self, provider, retriever, data_hub=None):
        super().__init__(provider, retriever)
        self.data_hub = data_hub
        self.market_provider = MarketDataProvider()

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        crop = self._extract_crop(message)
        district = self._extract_district(message)
        if not district:
            district = self._district_from_context(context)
        if not crop:
            profile_crops = re.findall(r"(?:गेहूँ|धान|wheat|rice|paddy|आलू|प्याज|टमाटर|सरसों|चना|अरहर|मक्का)", context)
            if profile_crops:
                crop = profile_crops[0]
        date = self._extract_date(message)

        if not crop:
            return self.structured_response(
                "market_intelligence",
                "किस फसल (जैसे: गेहूँ, धान, आलू) और मंडी/ज़िले के भाव जानना चाहते हैं?",
                status="clarification",
            )

        if self.data_hub:
            market = await self.data_hub.get_market(
                crop,
                district=district,
                state="Uttar Pradesh",
                date=date,
            )
            prices = market.get("data", [])
        else:
            prices = await self.market_provider.get_prices(
                crop,
                district,
                state="Uttar Pradesh",
                date=date,
            )

        if not prices:
            provider_status = (
                market.get("status", "unavailable")
                if self.data_hub
                else getattr(self.market_provider, "get_status", lambda: "unavailable")()
            )
            return self.structured_response(
                "market_intelligence",
                "वर्तमान में मंडी भाव के लिए कोई विश्वसनीय लाइव डेटा उपलब्ध नहीं है। कृपया कृषि विभाग की आधिकारिक वेबसाइट या स्थानीय मंडी समिति से ताज़ा स्रोत देखें।",
                status="unavailable",
                data={"crop": crop, "district": district, "prices": [], "provider_status": provider_status},
            )

        lines = []
        sources = []
        stale_count = 0
        for item in prices:
            mandi = item.get("mandi") or item.get("market") or "अज्ञात मंडी"
            updated_at = item.get("updated_at") or item.get("timestamp") or "अज्ञात समय"
            source = item.get("source") or "अज्ञात स्रोत"
            price_parts = [
                f"{label}: {item[label_key]}"
                for label, label_key in (
                    ("न्यूनतम", "min_price"),
                    ("अधिकतम", "max_price"),
                    ("मोडल", "modal_price"),
                )
                if item.get(label_key) not in (None, "")
            ]
            stale = self._is_stale(updated_at)
            stale_count += int(stale)
            stale_note = " — पुराना/अद्यतन नहीं" if stale else ""
            lines.append(
                f"{mandi}: {', '.join(price_parts) if price_parts else 'भाव फ़ील्ड उपलब्ध नहीं'} "
                f"(स्रोत: {source}, अद्यतन: {updated_at}{stale_note})"
            )
            sources.append(item)
        status = "stale" if stale_count == len(prices) else ("partial" if stale_count else "ok")
        return self.structured_response(
            "market_intelligence",
            "उपलब्ध मंडी भाव:\n" + "\n".join(lines),
            sources=sources,
            data={"crop": crop, "district": district, "prices": prices},
            status=status,
        )

    def _extract_crop(self, message: str) -> Optional[str]:
        if "गेहूँ" in message or "wheat" in message.lower(): return "wheat"
        if "धान" in message or "rice" in message.lower(): return "rice"
        lower = message.lower()
        known = (
            "आलू", "प्याज", "टमाटर", "सरसों", "चना", "अरहर", "मक्का",
            "soybean", "maize", "potato", "onion", "tomato", "mustard",
        )
        for commodity in known:
            if commodity in lower:
                return commodity
        if "भाव" in message or "price" in lower or "market" in lower:
            prefix = re.split(r"(?:का भाव|के भाव|भाव|price|market)", message, maxsplit=1, flags=re.I)[0]
            candidate = re.sub(r"किस फसल|किस commodity|का|के|की|बताएं|क्या|है|\?", "", prefix).strip()
            if candidate:
                return candidate
        return None

    def _extract_district(self, message: str) -> Optional[str]:
        districts = (
            "लखनऊ", "कानपुर", "आगरा", "मेरठ", "बरेली", "गोरखपुर",
            "वाराणसी", "प्रयागराज", "अलीगढ़", "झांसी",
        )
        for district in districts:
            if district in message:
                return district
        return None

    def _district_from_context(self, context: str) -> Optional[str]:
        districts = (
            "लखनऊ", "कानपुर", "आगरा", "मेरठ", "बरेली", "गोरखपुर",
            "वाराणसी", "प्रयागराज", "अलीगढ़", "झांसी",
        )
        for district in districts:
            if district in context:
                return district
        return None

    @staticmethod
    def _extract_date(message: str) -> Optional[str]:
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
            match = re.search(
                r"\d{4}-\d{2}-\d{2}"
                if fmt == "%Y-%m-%d"
                else r"\d{2}[/-]\d{2}[/-]\d{4}",
                message,
            )
            if match:
                return match.group(0)
        return None

    @staticmethod
    def _is_stale(timestamp) -> bool:
        if not timestamp:
            return True
        text = str(timestamp)
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                date = datetime.strptime(text[:10], fmt).date()
                return (datetime.now().date() - date).days > 7
            except ValueError:
                continue
        return True
