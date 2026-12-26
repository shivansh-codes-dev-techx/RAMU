import asyncio
from unittest.mock import AsyncMock, MagicMock
from app.agents.crop_health import CropHealthAgent

async def test_crop_health_agent():
    provider = AsyncMock()
    # Mocking Retriever as a MagicMock because it's not a coroutine in production
    retriever = MagicMock()
    agent = CropHealthAgent(provider, retriever)

    # Mock RAG evidence
    retriever.search.return_value = [{
        "metadata": {
            "crop": "wheat",
            "text": "गेहूँ में पीले धब्बे रतुआ रोग के लक्षण हो सकते हैं।",
            "title": "Wheat Manual",
        }
    }]

    # Mock LLM response
    provider.generate_response.return_value = "आपके गेहूँ में पीले धब्बे रतुआ रोग का संभावित संकेत हो सकते हैं। कृपया भौतिक निरीक्षण के लिए KVK से संपर्क करें।"

    response = await agent.get_response("गेहूँ में पत्तियों पर पीले धब्बे हो रहे हैं", context="")
    print(f"Agent Response: {response['response']}")
    assert "रतुआ" in response['response']

if __name__ == "__main__":
    asyncio.run(test_crop_health_agent())
