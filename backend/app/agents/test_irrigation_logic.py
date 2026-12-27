import asyncio
from app.agents.weather_water import WeatherWaterAgent
from app.agents.orchestrator import RAMUOrchestrator
from unittest.mock import AsyncMock, MagicMock
import pytest


def make_agent(evidence=None):
    provider = AsyncMock()
    provider.generate_response.return_value = "उपलब्ध प्रमाण के अनुसार सिंचाई का समय तय करें।"
    retriever = MagicMock()
    retriever.search.return_value = evidence if evidence is not None else [{
        "metadata": {"text": "गेहूँ में पहली सिंचाई 20-25 दिन में करें।", "title": "कृषि सलाह"}
    }]
    return WeatherWaterAgent(provider, retriever), retriever


def assert_irrigation_route(message):
    assert RAMUOrchestrator._is_irrigation_query(message.lower()) is True
    assert RAMUOrchestrator._is_current_weather_query(message.lower()) is False
    assert RAMUOrchestrator(MagicMock(), MagicMock())._heuristic_domains(message) == ["weather_water"]

async def test_irrigation_logic():
    # Mocking RAG and Provider
    provider = AsyncMock()
    provider.generate_response.return_value = "गेहूँ में पहली सिंचाई का समय उपलब्ध प्रमाण के अनुसार तय करें।"
    retriever = MagicMock()
    agent = WeatherWaterAgent(provider, retriever)

    # Mock weather for Kanpur
    agent.get_weather = AsyncMock(return_value={
        "current": {"temperature_2m": 25.0, "relative_humidity_2m": 50, "precipitation": 0.0},
        "daily": {"temperature_2m_max": [27.0], "temperature_2m_min": [12.0], "precipitation_sum": [0.0]}
    })

    # Mock RAG to return irrigation evidence
    retriever.search.return_value = [{
        "metadata": {"text": "गेहूँ में पहली सिंचाई 20-25 दिन में करें।", "title": "CSAUAT Kanpur Advisory"}
    }]

    response = await agent.get_response("क्या मुझे अभी गेहूँ में सिंचाई करनी चाहिए? कानपुर", context="")
    print(f"Agent Response: {response['response']}")
    assert "सिंचाई" in response['response']


@pytest.mark.asyncio
@pytest.mark.parametrize("message", [
    "गेहूँ की फसल में पहली सिंचाई कब करनी चाहिए?",
    "धान में सिंचाई कब करनी चाहिए?",
    "When should I irrigate wheat for the first time?",
])
async def test_crop_irrigation_without_location_uses_evidence(message):
    agent, retriever = make_agent()
    response = await agent.get_response(message)
    assert response["status"] == "ok"
    assert response["domain"] == "weather_water"
    assert "ज़िले" not in response["response"]
    assert retriever.search.called


def test_crop_irrigation_queries_do_not_get_weather_only_routing():
    for message in (
        "गेहूँ की फसल में पहली सिंचाई कब करनी चाहिए?",
        "धान में सिंचाई कब करनी चाहिए?",
        "When should I irrigate wheat for the first time?",
    ):
        assert_irrigation_route(message)


@pytest.mark.asyncio
async def test_current_weather_without_location_still_requires_location():
    agent, _ = make_agent()
    response = await agent.get_response("आज का मौसम देखकर गेहूँ में सिंचाई करनी चाहिए?")
    assert response["status"] == "clarification"
    assert "ज़िले" in response["response"]


@pytest.mark.asyncio
async def test_current_weather_with_location_uses_weather_path():
    agent, _ = make_agent(evidence=[])
    agent.get_weather = AsyncMock(return_value={
        "current": {"temperature_2m": 24.0, "relative_humidity_2m": 60, "precipitation": 0.0},
    })
    response = await agent.get_response("आज बरेली का मौसम कैसा है?")
    assert response["status"] == "ok"
    assert response["data"]["location"] == "बरेली"
    assert "मौसम जानकारी" in response["response"]


@pytest.mark.asyncio
async def test_crop_irrigation_without_evidence_is_honest():
    agent, _ = make_agent(evidence=[])
    response = await agent.get_response("गेहूँ में पहली सिंचाई कब करनी चाहिए?")
    assert response["status"] == "insufficient_evidence"
    assert "विश्वसनीय कृषि प्रमाण" in response["response"]

if __name__ == "__main__":
    asyncio.run(test_irrigation_logic())
