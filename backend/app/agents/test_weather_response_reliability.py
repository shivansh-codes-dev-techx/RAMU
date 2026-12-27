import pytest
from unittest.mock import AsyncMock, MagicMock

from app.agents.weather_water import WeatherWaterAgent
from app.services.ai_provider import ProviderTimeoutError


def evidence_result():
    return [{
        "score": 10,
        "metadata": {
            "title": "ICAR_Rabi_Advisory.pdf",
            "filename": "ICAR_Rabi_Advisory.pdf",
            "page": 134,
            "text": "Apply first irrigation at 22 DAS at the CRI stage. Apply first irrigation at 28-30 DAS in late sown wheat.",
        },
    }]


def make_agent(provider_response=None, side_effect=None, data_hub=None):
    provider = AsyncMock()
    if side_effect is not None:
        provider.generate_response.side_effect = side_effect
    else:
        provider.generate_response.return_value = provider_response
    retriever = MagicMock()
    retriever.search.return_value = evidence_result()
    return WeatherWaterAgent(provider, retriever, data_hub=data_hub), provider


@pytest.mark.asyncio
async def test_valid_hindi_response_is_returned_with_citation():
    agent, provider = make_agent("गेहूँ में पहली सिंचाई का समय उपलब्ध प्रमाण के अनुसार तय करें।")
    result = await agent.get_response("गेहूँ में पहली सिंचाई कब करनी चाहिए?")
    assert result["status"] == "ok"
    assert "सिंचाई सलाह" in result["response"]
    assert result["sources"][0]["title"] == "ICAR_Rabi_Advisory.pdf"
    assert provider.generate_response.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_response", [
    "This is an English answer about wheat irrigation.",
    "गेहूँ में सिंचाई ગુજરાતી જવાબ और English text के साथ।",
    "सिंचाई सिंचाई सिंचाई सिंचाई सिंचाई सिंचाई सिंचाई सिंचाई सिंचाई सिंचाई।",
])
async def test_bad_language_or_repetitive_response_retries_once_and_hides_raw_evidence(bad_response):
    agent, provider = make_agent(side_effect=[bad_response, bad_response])
    result = await agent.get_response("गेहूँ में पहली सिंचाई कब करनी चाहिए?")
    assert provider.generate_response.await_count == 2
    assert "विश्वसनीय हिंदी उत्तर अभी तैयार नहीं हो सका" in result["response"]
    assert "Apply first irrigation" not in result["response"]
    assert "ICAR_Rabi_Advisory.pdf" not in result["response"]
    assert result["sources"][0]["page"] == 134


@pytest.mark.asyncio
async def test_empty_provider_response_retries_once_and_preserves_sources():
    agent, provider = make_agent(side_effect=["", ""])
    result = await agent.get_response("गेहूँ में पहली सिंचाई कब करनी चाहिए?")
    assert provider.generate_response.await_count == 2
    assert result["status"] == "ok"
    assert "विश्वसनीय हिंदी उत्तर अभी तैयार नहीं हो सका" in result["response"]
    assert result["sources"][0]["title"] == "ICAR_Rabi_Advisory.pdf"


@pytest.mark.asyncio
async def test_provider_timeout_retries_at_most_once():
    agent, provider = make_agent(side_effect=[ProviderTimeoutError("timeout"), ProviderTimeoutError("timeout")])
    result = await agent.get_response("गेहूँ में पहली सिंचाई कब करनी चाहिए?")
    assert provider.generate_response.await_count == 2
    assert "विश्वसनीय हिंदी उत्तर अभी तैयार नहीं हो सका" in result["response"]


class WeatherHub:
    def __init__(self, result):
        self.result = result

    async def get_weather(self, location):
        return self.result


@pytest.mark.asyncio
async def test_weather_source_timestamp_and_freshness_are_preserved():
    hub = WeatherHub({
        "status": "available",
        "source": "Open-Meteo",
        "source_url": "https://api.open-meteo.com/v1/forecast",
        "source_type": "live",
        "freshness": "available",
        "updated_at": "2026-12-27T10:00",
        "data": {"current": {"temperature_2m": 19.5, "relative_humidity_2m": 84, "precipitation": 0}},
    })
    agent, _ = make_agent(data_hub=hub)
    result = await agent.get_response("आज बरेली का मौसम कैसा है?")
    source = result["sources"][0]
    assert source["source"] == "Open-Meteo"
    assert source["updated_at"] == "2026-12-27T10:00"
    assert source["source_type"] == "live"
    assert source["freshness"] == "available"


@pytest.mark.asyncio
async def test_cached_weather_is_not_labelled_live():
    hub = WeatherHub({
        "status": "available",
        "source": "Open-Meteo",
        "source_url": "https://api.open-meteo.com/v1/forecast",
        "source_type": "cached",
        "freshness": "cached",
        "updated_at": "2026-12-27T09:00",
        "data": {"current": {"temperature_2m": 19.5, "relative_humidity_2m": 84, "precipitation": 0}},
    })
    agent, _ = make_agent(data_hub=hub)
    result = await agent.get_response("आज बरेली का मौसम कैसा है?")
    assert result["sources"][0]["source_type"] == "cached"
    assert result["sources"][0]["freshness"] == "cached"


@pytest.mark.asyncio
async def test_unavailable_weather_is_not_labelled_live():
    hub = WeatherHub({
        "status": "unavailable",
        "source": "Open-Meteo",
        "source_url": "https://api.open-meteo.com/v1/forecast",
        "source_type": "unavailable",
        "freshness": "unknown",
        "updated_at": None,
        "data": {},
    })
    agent, _ = make_agent(data_hub=hub)
    result = await agent.get_response("आज बरेली का मौसम कैसा है?")
    assert result["status"] == "unavailable"
    assert result["sources"][0]["source_type"] == "unavailable"
    assert result["sources"][0]["freshness"] == "unknown"
