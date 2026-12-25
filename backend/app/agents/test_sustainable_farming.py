import asyncio
from unittest.mock import AsyncMock, MagicMock
from app.agents.sustainable_farming import SustainableFarmingAgent

async def test_sustainable_agent():
    provider = AsyncMock()
    retriever = MagicMock()
    agent = SustainableFarmingAgent(provider, retriever)

    # Mock RAG evidence
    retriever.search.return_value = [{
        "metadata": {"text": "पत्ती से खाद बनाना एक बेहतर विकल्प है।", "title": "Soil Manual"}
    }]

    # Mock LLM response
    provider.generate_response.return_value = "अवशेष जलाने के बजाय, खाद बनाना सबसे अच्छा विकल्प है।"

    response = await agent.get_response("पराली का क्या करें?", context="")
    print(f"Agent Response: {response['response']}")
    assert "खाद" in response['response']

if __name__ == "__main__":
    asyncio.run(test_sustainable_agent())
