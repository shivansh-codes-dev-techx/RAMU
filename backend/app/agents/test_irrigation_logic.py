import asyncio
from app.agents.weather_water import WeatherWaterAgent
from unittest.mock import AsyncMock, MagicMock

async def test_irrigation_logic():
    # Mocking RAG and Provider
    provider = AsyncMock()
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

if __name__ == "__main__":
    asyncio.run(test_irrigation_logic())
