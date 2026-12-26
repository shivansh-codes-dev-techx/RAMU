import re
from datetime import datetime
from typing import Dict, Any
from app.agents.base import Agent
from app.services.district_names import find_district_in_text
from app.services.gov_context import RAIN_SOURCE, rainfall_history_text
from app.services.weather_provider import WeatherProvider

class WeatherWaterAgent(Agent):
    def __init__(self, provider, retriever, data_hub=None):
        super().__init__(provider, retriever)
        self.data_hub = data_hub
        self.weather_provider = WeatherProvider()
        self.base_url = "https://api.open-meteo.com/v1/forecast"
        self.locations = self.weather_provider.locations

    async def get_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        return await self.weather_provider.get_weather(lat, lon)

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        location = next((name for name in self.locations if name in message), None)
        if not location:
            location = next((name for name in self.locations if name in context), None)
        if not location:
            return self.structured_response(
                "weather_water",
                "कृपया अपने गाँव या ज़िले का नाम बताएं ताकि मैं मौसम की जानकारी दे सकूँ।",
                status="clarification",
            )
        lat, lon = self.locations[location]

        if self.data_hub:
            weather_result = await self.data_hub.get_weather(location)
            weather = weather_result.get("data", {}) if weather_result.get("status") == "available" else {}
        else:
            weather = await self.get_weather(lat, lon)
        if not weather:
            return self.structured_response(
                "weather_water",
                "क्षमा करें, वर्तमान में मौसम की जानकारी उपलब्ध नहीं है।",
                status="unavailable",
                data={"location": location},
            )

        current = weather['current']
        response_text = f"मौसम जानकारी ({location}):\nतापमान: {current['temperature_2m']}°C\nनमी: {current['relative_humidity_2m']}%\nवर्षा: {current['precipitation']} mm"

        evidence = []
        if "सिंचाई" in message or "पानी" in message or "irrigation" in message.lower():
            filter_crop = "wheat" if ("गेहूँ" in message or "wheat" in message.lower()) else None
            try:
                evidence = self.retriever.search(
                    message,
                    filter_crop=filter_crop,
                    filter_region=None,
                )
            except TypeError:
                evidence = self.retriever.search(message)

        valid_evidence = [
            item for item in evidence
            if isinstance(item, dict)
            and isinstance(item.get("metadata"), dict)
            and str(item["metadata"].get("text", "")).strip()
        ]
        if valid_evidence:
            evidence_text = "\n".join(
                f"- {item['metadata']['text'].strip()}"
                for item in valid_evidence
            )
            summary = await self.generate_safely([
                {"role": "system", "content": (
                    "आप RAMU के मौसम और सिंचाई सहायक हैं। नीचे दिए मौसम और प्रमाण के आधार पर "
                    "सरल हिंदी (देवनागरी) में 3-4 वाक्यों में सिंचाई/पानी की सलाह दें। "
                    "प्रमाण में जो नहीं है वह न जोड़ें, कोई मात्रा या तारीख न गढ़ें। "
                    "सलाह केवल उसी फसल की दें जिसका ज़िक्र किसान ने किया हो; फसल न बताई हो तो सामान्य सलाह दें और फसल पूछें, "
                    "बाग़ान/फल की सलाह तभी दें जब किसान ने पूछा हो। "
                    "जानकारी अधूरी हो तो साफ़ बताएं और KVK से पूछने को कहें।\n\n"
                    f"{response_text}\n\nप्रमाण:\n{evidence_text}"
                )},
                {"role": "user", "content": message},
            ])
            if summary and self.is_mostly_hindi(summary):
                response_text += f"\n\nसिंचाई सलाह:\n{summary}"
            else:
                response_text += f"\n\nउपलब्ध स्रोत-सहायता:\n{evidence_text}"

        sources = [item["metadata"] for item in valid_evidence]
        if re.search(r"बारिश|वर्षा|बरसात|सिंचाई|पानी|rain|irrigation", message, re.I):
            this_month = datetime.now().month
            history = rainfall_history_text(
                find_district_in_text(location), [this_month, this_month % 12 + 1]
            )
            if history:
                response_text += f"\n\n{history}"
                sources.append(RAIN_SOURCE)
        return self.structured_response(
            "weather_water",
            response_text,
            sources=sources,
            data={"location": location, "weather": weather},
        )
