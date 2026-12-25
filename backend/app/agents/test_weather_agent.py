import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.agents.weather_water import WeatherWaterAgent

async def test_weather_agent():
    provider = AsyncMock()
    retriever = MagicMock()
    agent = WeatherWaterAgent(provider, retriever)

    # Production uses httpx.AsyncClient, so mock that established client.
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "current": {"temperature_2m": 20.0, "relative_humidity_2m": 50, "precipitation": 0.0}
    }
    with patch("app.services.weather_provider.httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):

        response = await agent.get_response("कानपुर का मौसम कैसा है?")
        print(f"Response: {response['response']}")
        assert "20.0°C" in response['response']

if __name__ == "__main__":
    asyncio.run(test_weather_agent())
