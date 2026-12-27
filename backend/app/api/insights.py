from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from app.services.weather_provider import WeatherProvider
from app.services.weather_irrigation import analyze_weather_irrigation
from app.services.market_provider import MarketDataProvider

router = APIRouter()


def _weather_condition(code):
    labels = {
        0: "साफ़ आसमान", 1: "मुख्यतः साफ़", 2: "आंशिक बादल", 3: "बादल",
        45: "कोहरा", 48: "कोहरा", 51: "हल्की बूंदाबांदी", 53: "बूंदाबांदी", 55: "घनी बूंदाबांदी",
        61: "हल्की बारिश", 63: "बारिश", 65: "तेज़ बारिश", 71: "हल्की बर्फ़", 73: "बर्फ़", 75: "घनी बर्फ़",
        80: "हल्की बौछार", 81: "बौछार", 82: "तेज़ बौछार", 95: "गरज के साथ बारिश", 96: "ओलों के साथ गरज", 99: "ओलों के साथ गरज",
    }
    return labels.get(code)

@router.get("/weather")
async def weather(district: str = Query(min_length=1), crop: str = "गेहूँ", stage: str = ""):
    provider = WeatherProvider()
    data = await provider.get_location_weather(district)
    if not data:
        raise HTTPException(404, "इस जिले के लिए अभी मौसम जानकारी उपलब्ध नहीं है।")
    current = dict(data.get("current", {}))
    current["condition"] = _weather_condition(current.get("weather_code"))
    weather_data = {**data, "current": current}
    analysis = analyze_weather_irrigation(crop, stage, weather_data)
    return {"district": district, "crop": crop, "stage": stage, "source": "Open-Meteo", "updated_at": current.get("time"), "current": current, "daily": data.get("daily", {}), "analysis": analysis}

@router.get("/mandi")
async def mandi(crop: str = Query(min_length=1), district: Optional[str] = None):
    provider = MarketDataProvider()
    rows = await provider.get_prices(crop, district=district, state="Uttar Pradesh")
    return {"crop": crop, "district": district, "status": provider.get_status(), "source": "data.gov.in / AGMARKNET", "items": rows}
