import asyncio
from unittest.mock import MagicMock
from app.agents.orchestrator import RAMUOrchestrator

class MockProvider:
    async def generate_response(self, messages, **kwargs):
        # Very simple classification logic for testing
        msg = messages[0]["content"]
        if "बीमारी" in msg: return "crop_health"
        if "कीमत" in msg: return "market_intelligence"
        return "crop_planning"

async def test_orchestrator_routing():
    provider = MockProvider()
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {"text": "गेहूँ बोने की कृषि सलाह", "title": "Test Advisory"}
    }]
    orchestrator = RAMUOrchestrator(provider, retriever)

    # Test crop planning route
    response = await orchestrator.route_and_get_response("गेहूँ कैसे बोएं?")
    assert response["response"]
    print("Routing test - planning (mocked): PASSED")

if __name__ == "__main__":
    asyncio.run(test_orchestrator_routing())
