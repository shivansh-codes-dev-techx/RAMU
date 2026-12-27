from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.crop_health import CropHealthAgent
from app.agents.crop_planning import CropPlanningAgent
from app.agents.sustainable_farming import SustainableFarmingAgent
from app.agents.weather_water import WeatherWaterAgent
from app.services.ai_provider import ProviderTimeoutError


def _evidence(text="गेहूँ की बुवाई और सिंचाई के लिए प्रमाणित सलाह।"):
    return [{"score": 10, "metadata": {"title": "ICAR test", "page": 4, "text": text}}]


@pytest.mark.asyncio
async def test_crop_planning_returns_original_provider_text_without_retry():
    provider = AsyncMock()
    original = "Gemini original response: गेहूँ की बुवाई के लिए यह उत्तर दिखना चाहिए।"
    provider.generate_response.return_value = original
    retriever = MagicMock()
    retriever.search.return_value = _evidence()

    result = await CropPlanningAgent(provider, retriever).get_response("गेहूँ की बुवाई बताएं")

    assert result["response"] == original
    assert provider.generate_response.await_count == 1


@pytest.mark.asyncio
async def test_sustainable_agent_returns_original_provider_text_without_retry():
    provider = AsyncMock()
    original = "Gemini residue answer: पराली को जलाने के बजाय खेत में मिलाने पर विचार करें।"
    provider.generate_response.return_value = original
    retriever = MagicMock()
    retriever.search.return_value = _evidence("Crop residue should be retained or incorporated, not burnt.")

    result = await SustainableFarmingAgent(provider, retriever).get_response("पराली प्रबंधन बताएं")

    assert result["response"] == original
    assert provider.generate_response.await_count == 1


@pytest.mark.asyncio
async def test_weather_irrigation_returns_original_provider_text_with_weather_header():
    provider = AsyncMock()
    original = "Gemini irrigation answer: गेहूँ की सिंचाई का निर्णय प्रमाण के अनुसार लें।"
    provider.generate_response.return_value = original
    retriever = MagicMock()
    retriever.search.return_value = _evidence()

    class WeatherHub:
        async def get_weather(self, location):
            return {
                "status": "available",
                "source": "Open-Meteo",
                "source_url": "https://api.open-meteo.com/v1/forecast",
                "source_type": "live",
                "freshness": "available",
                "updated_at": "2026-12-27T10:00",
                "data": {"current": {"temperature_2m": 20, "relative_humidity_2m": 80, "precipitation": 0}},
            }

    result = await WeatherWaterAgent(provider, retriever, data_hub=WeatherHub()).get_response(
        "आज बरेली के मौसम को देखते हुए गेहूँ में सिंचाई करनी चाहिए?"
    )

    assert original in result["response"]
    assert provider.generate_response.await_count == 1
    assert result["sources"][0]["source"] == "Open-Meteo"


@pytest.mark.asyncio
async def test_provider_failure_returns_fallback_without_regeneration():
    provider = AsyncMock()
    provider.generate_response.side_effect = ProviderTimeoutError("timeout")
    retriever = MagicMock()
    retriever.search.return_value = _evidence()

    result = await CropPlanningAgent(provider, retriever).get_response("गेहूँ की बुवाई बताएं")

    assert "AI सेवा" in result["response"]
    assert provider.generate_response.await_count == 1
