from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.crop_health import CropHealthAgent
from app.agents.crop_planning import CropPlanningAgent
from app.agents.market_intelligence import MarketIntelligenceAgent
from app.agents.orchestrator import RAMUOrchestrator
from app.agents.sustainable_farming import SustainableFarmingAgent


class Provider:
    def __init__(self, response="crop_planning"):
        self.response = response

    async def generate_response(self, messages, **kwargs):
        return self.response


@pytest.mark.asyncio
async def test_crop_planning_asks_clarification():
    agent = CropPlanningAgent(Provider(), MagicMock())
    result = await agent.get_response("मुझे फसल की योजना चाहिए")
    assert result["status"] == "clarification"
    assert result["domain"] == "crop_planning"


@pytest.mark.asyncio
async def test_crop_health_asks_for_missing_symptoms():
    agent = CropHealthAgent(Provider(), MagicMock())
    result = await agent.get_response("गेहूँ में समस्या है")
    assert result["status"] == "clarification"


@pytest.mark.asyncio
async def test_market_agent_never_fabricates_unavailable_prices():
    agent = MarketIntelligenceAgent(Provider(), MagicMock())
    agent.market_provider = MagicMock()
    agent.market_provider.get_prices = AsyncMock(return_value=[])
    result = await agent.get_response("गेहूँ का भाव क्या है?")
    assert result["status"] == "unavailable"
    assert result["data"]["prices"] == []


@pytest.mark.asyncio
async def test_sustainable_agent_structured_insufficient_evidence():
    retriever = MagicMock()
    retriever.search.return_value = []
    agent = SustainableFarmingAgent(Provider(), retriever)
    result = await agent.get_response("मृदा स्वास्थ्य सुधारें")
    assert result["status"] == "insufficient_evidence"
    assert result["domain"] == "sustainable_farming"


@pytest.mark.asyncio
async def test_orchestrator_routes_multi_domain_query():
    retriever = MagicMock()
    retriever.search.return_value = []
    orchestrator = RAMUOrchestrator(Provider("crop_planning"), retriever)
    result = await orchestrator.route_and_get_response(
        "गेहूँ की सिंचाई और मंडी भाव दोनों बताएं"
    )
    assert result["domains"] == ["market_intelligence", "weather_water"]
    assert result["domain"] == "multi_domain"
