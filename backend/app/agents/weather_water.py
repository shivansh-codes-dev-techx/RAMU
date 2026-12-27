import re
from datetime import datetime
from typing import Dict, Any
from app.agents.base import Agent
from app.services.district_names import find_district_in_text
from app.services.gov_context import RAIN_SOURCE, rainfall_history_text
from app.services.weather_provider import WeatherProvider

class WeatherWaterAgent(Agent):
    _IRRIGATION_TERMS = ("सिंचाई", "irrigation", "irrigate", "watering", "पानी देना", "पानी की जरूरत")
    _WEATHER_TERMS = (
        "मौसम", "बारिश", "वर्षा", "तापमान", "पूर्वानुमान",
        "weather", "rain", "rainfall", "temperature", "forecast",
    )
    _EVIDENCE_TERMS = (
        "सिंचाई", "irrigation", "first irrigation", "पहली", "cri", "दिन", "days",
        "बारिश", "वर्षा", "rainfall", "soil", "मिट्टी",
    )

    def __init__(self, provider, retriever, data_hub=None):
        super().__init__(provider, retriever)
        self.data_hub = data_hub
        self.weather_provider = WeatherProvider()
        self.base_url = "https://api.open-meteo.com/v1/forecast"
        self.locations = self.weather_provider.locations

    async def get_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        return await self.weather_provider.get_weather(lat, lon)

    @staticmethod
    def _weather_source(provenance: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "title": "Open-Meteo",
            "source": "Open-Meteo",
            "source_url": provenance.get("source_url"),
            "updated_at": provenance.get("updated_at"),
            "source_type": provenance.get("source_type", "unavailable"),
            "freshness": provenance.get("freshness", "unknown"),
        }

    @classmethod
    def _focused_excerpt(cls, text: str, max_chars: int = 700) -> str:
        clean = " ".join(str(text or "").split())
        if len(clean) <= max_chars:
            return clean
        parts = [part.strip() for part in re.split(r"(?<=[.!?।])\s+", clean) if part.strip()]
        relevant = [part for part in parts if any(term in part.lower() for term in cls._EVIDENCE_TERMS)]
        excerpt = " ".join(relevant) or clean
        return excerpt[:max_chars].rstrip() + ("…" if len(excerpt) > max_chars else "")

    @classmethod
    def _focused_evidence(cls, evidence, max_items: int = 2, max_chars: int = 700):
        selected = []
        for item in sorted(evidence, key=lambda value: value.get("score", 0), reverse=True):
            metadata = item.get("metadata", {})
            excerpt = cls._focused_excerpt(metadata.get("text", ""), max_chars=max_chars)
            if not excerpt:
                continue
            selected.append({
                "item": item,
                "excerpt": excerpt,
                "citation": f"{metadata.get('title') or metadata.get('filename') or 'उपलब्ध स्रोत'}, पृष्ठ {metadata.get('page', 'अज्ञात')}",
            })
            if len(selected) >= max_items:
                break
        return selected

    @staticmethod
    def _unsupported_script_ratio(text: str) -> float:
        letters = [char for char in str(text or "") if char.isalpha()]
        if not letters:
            return 1.0
        unsupported = sum(
            1 for char in letters
            if not ("\u0900" <= char <= "\u097f" or "a" <= char.lower() <= "z")
        )
        return unsupported / len(letters)

    @classmethod
    def _valid_farmer_hindi(cls, response: str, evidence_text: str) -> bool:
        text = str(response or "").strip()
        if not text or not cls.valid_farmer_hindi(text, evidence_text=evidence_text):
            return False
        if cls._unsupported_script_ratio(text) > 0.03:
            return False
        letters = [char for char in text if char.isalpha()]
        latin_ratio = sum(1 for char in letters if "a" <= char.lower() <= "z") / max(len(letters), 1)
        if latin_ratio > 0.35:
            return False
        tokens = re.findall(r"[\w\u0900-\u097f]+", text.lower())
        if len(tokens) >= 10 and len(set(tokens)) / len(tokens) < 0.45:
            return False
        if re.search(r"(.)\1{5,}", text):
            return False
        normalized_response = " ".join(text.lower().split())
        normalized_evidence = " ".join(str(evidence_text or "").lower().split())
        if len(normalized_evidence) >= 120:
            for start in range(0, max(1, len(normalized_evidence) - 119), 80):
                if normalized_evidence[start:start + 120] in normalized_response:
                    return False
        return True

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        message_lower = message.lower()
        combined_text = f"{message}\n{context}".lower()
        irrigation_query = any(term in combined_text for term in self._IRRIGATION_TERMS)
        current_weather_query = any(term in message_lower for term in self._WEATHER_TERMS)
        location = next((name for name in self.locations if name in message), None)
        if not location:
            location = next((name for name in self.locations if name in context), None)
        if not location and (current_weather_query or not irrigation_query):
            return self.structured_response(
                "weather_water",
                "कृपया अपने गाँव या ज़िले का नाम बताएं ताकि मैं मौसम की जानकारी दे सकूँ।",
                status="clarification",
            )

        weather = {}
        weather_provenance = {
            "source": "Open-Meteo",
            "source_url": self.base_url,
            "source_type": "not_requested",
            "freshness": "not_requested",
            "updated_at": None,
        }
        response_text = ""
        if current_weather_query:
            lat, lon = self.locations[location]
            if self.data_hub:
                weather_result = await self.data_hub.get_weather(location)
                weather = weather_result.get("data", {}) if weather_result.get("status") == "available" else {}
                weather_provenance = {
                    key: weather_result.get(key)
                    for key in ("source", "source_url", "source_type", "freshness", "updated_at")
                }
            else:
                weather = await self.get_weather(lat, lon)
                current_time = weather.get("current", {}).get("time") if isinstance(weather, dict) else None
                weather_provenance.update({
                    "source_type": "live" if weather else "unavailable",
                    "freshness": "available" if weather else "unknown",
                    "updated_at": current_time,
                })
            weather_source = self._weather_source(weather_provenance)
            if not weather:
                return self.structured_response(
                    "weather_water",
                    "क्षमा करें, वर्तमान में मौसम की जानकारी उपलब्ध नहीं है।",
                    sources=[weather_source],
                    status="unavailable",
                    data={"location": location, "weather_provenance": weather_provenance},
                )
            current = weather["current"]
            response_text = (
                f"मौसम जानकारी ({location}):\n"
                f"तापमान: {current['temperature_2m']}°C\n"
                f"नमी: {current['relative_humidity_2m']}%\n"
                f"वर्षा: {current['precipitation']} mm"
            )
        else:
            weather_source = None

        evidence = []
        if irrigation_query:
            filter_crop = "wheat" if any(term in combined_text for term in ("गेहूँ", "गेहूं", "wheat")) else None
            if any(term in combined_text for term in ("धान", "rice", "paddy")):
                filter_crop = "rice"
            try:
                evidence = self.retriever.search(message, filter_crop=filter_crop, filter_region=None)
            except TypeError:
                evidence = self.retriever.search(message)

        valid_evidence = [
            item for item in evidence
            if isinstance(item, dict)
            and isinstance(item.get("metadata"), dict)
            and str(item["metadata"].get("text", "")).strip()
        ]
        focused = self._focused_evidence(valid_evidence)
        citations = [entry["item"]["metadata"] for entry in focused]
        sources = ([weather_source] if weather_source else []) + citations

        if focused:
            evidence_text = "\n\n".join(
                f"[स्रोत: {entry['citation']}]\n{entry['excerpt']}"
                for entry in focused
            )
            regional_note = (
                "इन स्रोतों में क्षेत्रीय मेटाडेटा उपलब्ध नहीं है। इन्हें सामान्य/राष्ट्रीय कृषि मार्गदर्शन के रूप में बताएं; "
                "इन्हें बरेली या पश्चिमी उत्तर प्रदेश की विशेष सिफारिश न कहें।"
            )
            prompt_context = f"{response_text}\n\n" if response_text else ""
            prompt = (
                "आप RAMU के मौसम और सिंचाई सहायक हैं। केवल नीचे दिए प्रमाण के आधार पर सरल, प्राकृतिक देवनागरी हिंदी में 3-4 वाक्य लिखें। "
                "किसान के प्रश्न का सीधा उत्तर दें। प्रमाण में न दी गई मात्रा, तारीख, मौसम-आधारित निष्कर्ष या सिफारिश न जोड़ें। "
                f"{regional_note}\n{prompt_context}प्रमाण:\n{evidence_text}"
            )
            response = await self.generate_direct([
                {"role": "system", "content": prompt},
                {"role": "user", "content": message},
            ])
            if response:
                response_text = f"{response_text}\n\nसिंचाई सलाह:\n{response}".strip()
            else:
                response_text = (
                    f"{response_text}\n\nविश्वसनीय हिंदी उत्तर अभी तैयार नहीं हो सका। "
                    "नीचे दिए स्रोतों को स्थानीय कृषि अधिकारी या KVK की सलाह के साथ देखें।"
                ).strip()
        elif irrigation_query:
            return self.structured_response(
                "weather_water",
                "क्षमा करें, इस सिंचाई प्रश्न के लिए विश्वसनीय कृषि प्रमाण उपलब्ध नहीं है। कृपया स्थानीय कृषि अधिकारी या KVK से सलाह लें।",
                sources=sources,
                status="insufficient_evidence",
                data={"location": location, "weather_provenance": weather_provenance},
            )

        return self.structured_response(
            "weather_water",
            response_text,
            sources=sources,
            data={"location": location, "weather": weather, "weather_provenance": weather_provenance},
        )
