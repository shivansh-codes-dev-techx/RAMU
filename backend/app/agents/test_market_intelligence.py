import asyncio
from unittest.mock import AsyncMock
from app.agents.market_intelligence import MarketIntelligenceAgent

async def test_market_agent():
    provider = AsyncMock()
    retriever = AsyncMock()
    agent = MarketIntelligenceAgent(provider, retriever)

    # Test unavailable data behavior
    response = await agent.get_response("गेहूँ का भाव क्या है?", context="")
    print(f"Agent Response: {response['response']}")
    assert "उपलब्ध नहीं" in response['response']

if __name__ == "__main__":
    asyncio.run(test_market_agent())
