from typing import Dict, Optional

import httpx


class WeatherProvider:
    def __init__(self):
        self.base_url = "https://api.open-meteo.com/v1/forecast"
        self.locations = {
            "कानपुर": (26.4499, 80.3319),
            "लखनऊ": (26.8467, 80.9462),
            "बरेली": (28.3670, 79.4304),
            "आगरा": (27.1767, 78.0081),
            "मेरठ": (28.9845, 77.7064),
            "गोरखपुर": (26.7606, 83.3732),
            "वाराणसी": (25.3176, 82.9739),
            "प्रयागराज": (25.4358, 81.8463),
            "अलीगढ़": (27.8974, 78.0880),
            "झांसी": (25.4484, 78.5685),
        }

    async def get_weather(self, lat: float, lon: float) -> Dict:
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "Asia/Kolkata",
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(self.base_url, params=params)
            response.raise_for_status()
            payload = response.json()
        if not isinstance(payload, dict):
            return {}
        current = payload.get("current")
        if not isinstance(current, dict):
            return {}
        required = ("temperature_2m", "relative_humidity_2m", "precipitation")
        if not all(key in current for key in required):
            return {}
        return payload

    async def get_location_weather(self, location: str) -> Dict:
        coordinates = self.locations.get(location)
        if not coordinates:
            return {}
        return await self.get_weather(*coordinates)
