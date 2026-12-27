from typing import Any, Dict, List


def _number(value):
    return value if isinstance(value, (int, float)) else None


def _forecast_totals(daily: Dict[str, Any]):
    rainfall = [_number(v) for v in daily.get("precipitation_sum", [])[:2]]
    probability = [_number(v) for v in daily.get("precipitation_probability_max", [])[:2]]
    wind = [_number(v) for v in daily.get("wind_speed_10m_max", [])[:2]]
    return (
        sum(v for v in rainfall if v is not None) if rainfall else None,
        max((v for v in probability if v is not None), default=None),
        max((v for v in wind if v is not None), default=None),
    )


def analyze_weather_irrigation(crop: str, stage: str, weather: Dict[str, Any]) -> Dict[str, Any]:
    """Return conservative, weather-grounded irrigation guidance without claiming field moisture."""
    if not weather or not isinstance(weather.get("current"), dict):
        return {"recommendations": [], "uncertainty": "मौसम उपलब्ध नहीं है; सिंचाई सलाह नहीं बनाई गई।"}

    current = weather["current"]
    daily = weather.get("daily") or {}
    temperature = _number(current.get("temperature_2m"))
    humidity = _number(current.get("relative_humidity_2m"))
    rainfall_now = _number(current.get("precipitation"))
    wind_now = _number(current.get("wind_speed_10m"))
    forecast_rain, rain_probability, forecast_wind = _forecast_totals(daily)
    meaningful_rain = (forecast_rain is not None and forecast_rain >= 5) or (rain_probability is not None and rain_probability >= 60)
    strong_wind = (wind_now is not None and wind_now >= 25) or (forecast_wind is not None and forecast_wind >= 25)
    hot_dry = temperature is not None and temperature >= 35 and (rain_probability is None or rain_probability < 40)
    wet_signal = (rainfall_now is not None and rainfall_now >= 5) or meaningful_rain

    recommendations: List[str] = []
    if meaningful_rain:
        recommendations.append("अगले 24–48 घंटे में बारिश की संभावना/मात्रा अधिक है; खेत की नमी देखकर सिंचाई कुछ समय टालें, ताकि पानी व्यर्थ न जाए।")
    else:
        recommendations.append("बारिश का मजबूत संकेत नहीं दिख रहा; सिंचाई शुरू करने से पहले खेत की ऊपरी मिट्टी की नमी हाथ से जाँचें। मौसम डेटा मिट्टी की वास्तविक नमी नहीं बताता।")

    if hot_dry:
        recommendations.append(f"तापमान {temperature:g}°C और बारिश की संभावना कम है; {crop} की {stage or 'चुनी हुई'} अवस्था में पौधों में मुरझाने के लक्षण हों तो स्थानीय कृषि सलाह के अनुसार सिंचाई पर विचार करें।")
    elif wet_signal:
        recommendations.append("बारिश/गीलापन होने पर खेत में पानी खड़ा न रहने दें; नालियों और निकास की जाँच करें, खासकर भारी मिट्टी में।")
    else:
        recommendations.append(f"{crop} की {stage or 'चुनी हुई'} अवस्था के अनुसार ही सिंचाई का समय तय करें; केवल कैलेंडर देखकर अतिरिक्त पानी न दें।")

    if strong_wind:
        recommendations.append("हवा तेज़ रहने पर छिड़काव और तेज़ फुहार वाली सिंचाई रोककर हवा कम होने का इंतज़ार करें, ताकि पानी/दवा बहकर न जाए।")
    elif humidity is not None and humidity >= 80:
        recommendations.append("नमी अधिक है; पत्तियों और खेत में लंबे समय तक गीलापन रहने पर रोग के लक्षण देखें और अनावश्यक पानी/छिड़काव से बचें।")
    else:
        recommendations.append("सुबह खेत की नमी, पौधों की पत्तियों और मौसम की अगली अपडेट देखकर निर्णय दोबारा जाँचें।")

    recommendations.append("यह मौसम-आधारित अनुमान है; खेत में सेंसर या आपकी नमी-जाँच के बिना वास्तविक मिट्टी की नमी और पानी की मात्रा निश्चित नहीं बताई जा सकती।")
    return {
        "recommendations": recommendations[:5],
        "uncertainty": "मौसम बदल सकता है; सिंचाई से पहले खेत की वास्तविक नमी और जल-निकास स्वयं जाँचें।",
        "inputs": {"crop": crop, "stage": stage, "temperature": temperature, "humidity": humidity, "rainfall_now": rainfall_now, "forecast_rainfall_48h": forecast_rain, "rain_probability": rain_probability, "wind_speed": wind_now, "forecast_wind": forecast_wind},
    }
