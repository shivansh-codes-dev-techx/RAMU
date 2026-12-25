import asyncio
from app.agents.weather_water import WeatherWaterAgent
from unittest.mock import AsyncMock

async def test_live_api():
    agent = WeatherWaterAgent(None, None)
    # Kanpur
    data = await agent.get_weather(26.4499, 80.3319)
    if data:
        print("API Test: SUCCESS")
        print(f"Current Temp: {data['current']['temperature_2m']}")
        print(f"Daily Max: {data['daily']['temperature_2m_max'][0]}")
    else:
        print("API Test: FAILED")

if __name__ == "__main__":
    asyncio.run(test_live_api())
