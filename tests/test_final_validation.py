from types import SimpleNamespace

import pytest

from app.agents.crop_health import CropHealthAgent
from app.agents.market_intelligence import MarketIntelligenceAgent
from app.agents.orchestrator import RAMUOrchestrator
from app.services.district_names import find_districts_in_text


@pytest.mark.asyncio
async def test_crop_health_is_honest_about_unsupported_crops():
    agent = CropHealthAgent(SimpleNamespace(), SimpleNamespace())
    res = await agent.get_response("आलू की पत्तियाँ पीली पड़ रही हैं, कौन सी दवा कितनी डालूँ?")
    assert res["status"] == "unsupported_crop" and "KVK" in res["response"]
    # a wheat conversation must not hijack a later potato question
    res = await agent.get_response("आलू की पत्तियों पर धब्बे हैं", context="User: गेहूँ में रोग\nRAMU: ठीक है")
    assert res["status"] == "unsupported_crop"
    # words that merely contain a crop name are not crops ("सूचना" contains "चना")
    res = await agent.get_response("सूचना चाहिए")
    assert res["status"] == "clarification"


def test_find_districts_in_text_orders_and_masks_longer_names():
    assert find_districts_in_text("लखनऊ और कानपुर में आलू का भाव") == ["lucknow", "kanpurnagar"]
    assert find_districts_in_text("कानपुर देहात का भाव") == ["kanpurdehat"]
    assert find_districts_in_text("कानपुर कानपुर लखनऊ") == ["kanpurnagar", "lucknow"]
    assert find_districts_in_text("मौसम") == []


class Hub:
    def __init__(self, data):
        self.data, self.calls = data, []

    async def get_market(self, crop, district=None, state=None, mandi=None, commodity=None, date=None):
        self.calls.append(district)
        rows = self.data.get(district, [])
        return {"status": "available" if rows else "no_records", "data": rows, "history": rows}


def _row(mandi, modal, day="24/12/2026"):
    return {"mandi": mandi, "updated_at": day, "modal_price": str(modal), "source": "data.gov.in / AGMARKNET"}


@pytest.mark.asyncio
async def test_market_agent_compares_districts_and_reports_missing_ones():
    hub = Hub({"लखनऊ": [_row("A", 800, "23/12/2026")], "कानपुर नगर": [_row("B", 650), _row("C", 700)]})
    agent = MarketIntelligenceAgent(SimpleNamespace(), SimpleNamespace(), data_hub=hub)
    res = await agent.get_response("लखनऊ और कानपुर में आलू का भाव तुलना करके बताओ")
    assert hub.calls == ["लखनऊ", "कानपुर नगर"]
    text = res["response"]
    assert "तुलना" in text and "₹800" in text and "₹675" in text and "23/12/2026" in text and "24/12/2026" in text
    assert res["data"]["scope"] == "comparison" and res["status"] == "ok"

    hub = Hub({"लखनऊ": [_row("A", 800)]})
    res = await MarketIntelligenceAgent(SimpleNamespace(), SimpleNamespace(), data_hub=hub).get_response(
        "लखनऊ और आगरा में आलू का भाव")
    assert "आगरा: हाल का भाव डेटा में नहीं मिला" in res["response"] and res["status"] == "partial"

    hub = Hub({})
    res = await MarketIntelligenceAgent(SimpleNamespace(), SimpleNamespace(), data_hub=hub).get_response(
        "लखनऊ और आगरा में आलू का भाव")
    assert res["status"] == "unavailable" and res["data"]["prices"] == []


def test_water_saving_questions_route_to_sustainable_farming():
    orch = RAMUOrchestrator(SimpleNamespace(), retriever=SimpleNamespace())
    assert orch._heuristic_domains("गेहूँ में पानी बचाने के तरीके बताओ") == ["sustainable_farming"]


def test_market_crop_extraction_handles_common_wheat_spellings():
    from app.agents.market_intelligence import MarketIntelligenceAgent

    extract = MarketIntelligenceAgent._extract_crop
    for text in ("कानपुर में गेहूं का मंडी भाव क्या है?", "गेहूँ का भाव", "गेंहू भाव", "wheat price"):
        assert extract(None, text) == "wheat", text
