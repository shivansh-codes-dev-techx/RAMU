import asyncio

from app.agents.orchestrator import RAMUOrchestrator
from app.rag.agricultural_dictionary import AgriculturalDictionary
from app.services.scope_guard import ScopeGuard


def test_hindi_non_agri_query_is_out_of_scope_even_with_context():
    guard = ScopeGuard(provider=None)
    result = asyncio.run(guard.check_scope("क्रिकेट का स्कोर बताओ", context="User: गेहूँ में सिंचाई"))
    assert result.classification == "OUT_OF_SCOPE"


def test_residue_queries_route_to_sustainable_farming():
    orch = RAMUOrchestrator.__new__(RAMUOrchestrator)
    assert orch._heuristic_domains("पराली प्रबंधन कैसे करें?") == ["sustainable_farming"]


def test_soil_health_query_expands_to_english_terms():
    expanded = AgriculturalDictionary().expand_query("मिट्टी की सेहत कैसे सुधारें?")
    assert {"soil", "health", "improve"} <= set(expanded.split())



def test_is_mostly_hindi_rejects_english_echo():
    from app.agents.base import Agent

    assert Agent.is_mostly_hindi("गेहूँ की पहली सिंचाई बुवाई के 20-25 दिन बाद करें। KVK से पूछें।")
    assert not Agent.is_mostly_hindi("In Kanpur, when should the first irrigation be done for wheat crops?")
    assert not Agent.is_mostly_hindi("")


def test_nursery_and_transplanting_route_to_crop_planning():
    orch = RAMUOrchestrator.__new__(RAMUOrchestrator)
    assert orch._heuristic_domains("धान की नर्सरी कब डालें?") == ["crop_planning"]
    assert orch._heuristic_domains("धान की रोपाई कब करें") == ["crop_planning"]
    assert "crop_planning" not in orch._heuristic_domains("पौधे की पत्तियों पर कीट लगे हैं")


def test_irrigation_hides_raw_evidence_when_ai_output_is_not_hindi():
    from unittest.mock import AsyncMock, MagicMock
    from app.agents.weather_water import WeatherWaterAgent

    provider = AsyncMock()
    provider.generate_response.return_value = "In Kanpur, when should the first irrigation be done?"
    retriever = MagicMock()
    retriever.search.return_value = [{"metadata": {"text": "Wheat first irrigation at 20-25 days.", "title": "doc.pdf", "page": 2}}]
    agent = WeatherWaterAgent(provider, retriever)
    agent.get_weather = AsyncMock(return_value={"current": {"temperature_2m": 20.0, "relative_humidity_2m": 70, "precipitation": 0.0}})

    result = asyncio.run(agent.get_response("कानपुर में गेहूँ की पहली सिंचाई कब करें?"))

    assert "In Kanpur, when should" not in result["response"]
    assert "Wheat first irrigation at 20-25 days." not in result["response"]
    assert "विश्वसनीय हिंदी उत्तर अभी तैयार नहीं हो सका" in result["response"]
    assert provider.generate_response.await_count == 2
    assert result["sources"] and result["sources"][0]["page"] == 2
