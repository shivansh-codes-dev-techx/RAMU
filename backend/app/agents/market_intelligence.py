from datetime import datetime
import re
from typing import Dict, Any, Optional
from app.agents.base import Agent
from app.services.district_names import find_district_in_text, find_districts_in_text, hindi_name
from app.services.gov_data_service import trend_from_history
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

        compared = [hindi_name(k) for k in find_districts_in_text(message)]
        if self.data_hub and len(compared) >= 2:
            return await self._compare_districts(crop, compared[:3], date)

        fallback_state = False
        history = []
        if self.data_hub:
            market = await self.data_hub.get_market(
                crop,
                district=district,
                state="Uttar Pradesh",
                date=date,
            )
            prices = market.get("data", [])
            if not prices and district and market.get("status") == "no_records":
                state_market = await self.data_hub.get_market(
                    crop, district=None, state="Uttar Pradesh", date=date
                )
                if state_market.get("data"):
                    market, prices, fallback_state = state_market, state_market["data"], True
            history = market.get("history") or []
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
        shown = sorted(prices, key=lambda p: str(p.get("mandi") or ""))
        if fallback_state:
            shown = shown[:6]
        else:
            shown = shown[:10]
        for item in shown:
            mandi = item.get("mandi") or item.get("market") or "अज्ञात मंडी"
            if item.get("variety"):
                mandi = f"{mandi} [{item['variety']}]"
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
        status = "stale" if stale_count == len(shown) else ("partial" if stale_count else "ok")
        header = "उपलब्ध मंडी भाव (₹ प्रति क्विंटल):"
        if fallback_state:
            where = f"{district} ज़िले" if district else "आपके ज़िले"
            header = (
                f"{where} का हाल का भाव डेटा में नहीं मिला। नीचे उत्तर प्रदेश की कुछ अन्य मंडियों का "
                "भाव है (सभी मंडियाँ नहीं), जो आपके ज़िले का भाव नहीं है:"
            )
        text = header + "\n" + "\n".join(lines)
        if len(prices) > len(shown):
            text += f"\n(कुल {len(prices)} प्रविष्टियों में से {len(shown)} दिखाई गई हैं।)"
        trend = self._trend_line(history, crop, district if not fallback_state else None)
        if trend:
            text += "\n" + trend
        text += "\nभाव सरकारी AGMARKNET (data.gov.in) के अनुसार हैं; बेचने से पहले अपनी मंडी में पुष्टि कर लें।"
        return self.structured_response(
            "market_intelligence",
            text,
            sources=sources,
            data={"crop": crop, "district": district, "prices": prices, "scope": "state" if fallback_state else "district"},
            status=status,
        )

    async def _compare_districts(self, crop, districts, date) -> Dict[str, Any]:
        lines, found, all_rows = [], 0, []
        for name in districts:
            market = await self.data_hub.get_market(crop, district=name, state="Uttar Pradesh", date=date)
            rows = market.get("data") or []
            modal = []
            for row in rows:
                try:
                    modal.append(float(row["modal_price"]))
                except (KeyError, TypeError, ValueError):
                    continue
            if not modal:
                lines.append(f"{name}: हाल का भाव डेटा में नहीं मिला।")
                continue
            found += 1
            all_rows.extend(rows)
            day = rows[0].get("updated_at", "अज्ञात तिथि")
            stale = " — पुराना/अद्यतन नहीं" if self._is_stale(day) else ""
            lines.append(
                f"{name}: औसत मोडल भाव ₹{sum(modal) / len(modal):.0f} "
                f"(₹{min(modal):.0f} से ₹{max(modal):.0f}, {len(modal)} प्रविष्टियाँ, तिथि: {day}{stale})"
            )
        if not found:
            return self.structured_response(
                "market_intelligence",
                "इन ज़िलों के लिए हाल का मंडी भाव डेटा नहीं मिला। कृपया स्थानीय मंडी समिति से पूछें।",
                status="unavailable",
                data={"crop": crop, "districts": districts, "prices": []},
            )
        text = (
            "ज़िलों के मंडी भाव की तुलना (₹ प्रति क्विंटल):\n" + "\n".join(lines)
            + "\nयह अलग-अलग मंडियों और किस्मों का औसत है, इसलिए केवल मोटा अंदाज़ा है। "
            "भाव सरकारी AGMARKNET (data.gov.in) के अनुसार हैं; बेचने से पहले अपनी मंडी में पुष्टि कर लें।"
        )
        return self.structured_response(
            "market_intelligence",
            text,
            sources=all_rows,
            data={"crop": crop, "districts": districts, "prices": all_rows, "scope": "comparison"},
            status="ok" if found == len(districts) else "partial",
        )

    @staticmethod
    def _trend_line(history, crop, district) -> Optional[str]:
        trend = trend_from_history(history)
        if not trend:
            return None
        return (
            f"रुझान: {trend['earlier_date']} को औसत मोडल भाव लगभग ₹{trend['earlier_avg']:.0f} था, "
            f"{trend['latest_date']} को ₹{trend['latest_avg']:.0f} ({trend['change_pct']:+.1f}%)। "
            "यह अलग-अलग मंडियों के औसत पर आधारित केवल संकेत है।"
        )

    def _extract_crop(self, message: str) -> Optional[str]:
        if any(w in message for w in ("गेहूँ", "गेहूं", "गेंहू", "गेहु")) or "wheat" in message.lower(): return "wheat"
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
        return hindi_name(find_district_in_text(message))

    def _district_from_context(self, context: str) -> Optional[str]:
        return hindi_name(find_district_in_text(context))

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
