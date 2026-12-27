from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.crop_planning import CropPlanningAgent
from app.agents.sustainable_farming import SustainableFarmingAgent
from app.agents.weather_water import WeatherWaterAgent
from app.agents.base import Agent


def _evidence(text, title="कृषि सलाह"):
    return [{"score": 10, "metadata": {"title": title, "page": 4, "text": text}}]


def test_devanagari_percentage_alone_does_not_pass_meaningfulness_check():
    assert not Agent.valid_farmer_hindi("कषरवण नलमषक कषरवण नलमषक कषरवण")
    assert Agent.valid_farmer_hindi(
        "हैप्पी सीडर से गेहूँ की बुवाई करें और मिट्टी में पर्याप्त नमी रखें।",
        evidence_text="गेहूँ की बुवाई के लिए हैप्पी सीडर और मिट्टी की नमी का ध्यान रखें।",
    )


@pytest.mark.asyncio
async def test_crop_planning_rejects_english_output_and_retries_once():
    provider = AsyncMock()
    provider.generate_response.side_effect = [
        "Based on the available documents, wheat should be irrigated carefully.",
        "गेहूँ की सिंचाई का समय उपलब्ध प्रमाण के अनुसार तय करें। मिट्टी की नमी भी देखें।",
    ]
    retriever = MagicMock()
    retriever.search.return_value = _evidence("गेहूँ की सिंचाई का समय मिट्टी और फसल अवस्था देखकर तय करें।")

    result = await CropPlanningAgent(provider, retriever).get_response("गेहूँ की सिंचाई बताएं")

    assert result["status"] == "ok"
    assert result["response"].startswith("गेहूँ")
    assert provider.generate_response.await_count == 2


@pytest.mark.asyncio
async def test_residue_generation_returns_safe_fallback_after_gibberish():
    provider = AsyncMock()
    provider.generate_response.side_effect = ["ગુજરાતી gibberish gibberish", "अर्थहीन अर्थहीन अर्थहीन अर्थहीन अर्थहीन"]
    retriever = MagicMock()
    retriever.search.return_value = _evidence(
        "Crop residue should be retained or incorporated in the soil and should not be burnt.",
        title="ICAR Advisory",
    )

    result = await SustainableFarmingAgent(provider, retriever).get_response("गेहूँ की पराली का क्या करें?")

    assert result["status"] == "insufficient_evidence"
    assert "विश्वसनीय हिंदी उत्तर" in result["response"]
    assert "gibberish" not in result["response"]
    assert result["sources"][0]["title"] == "ICAR Advisory"
    assert provider.generate_response.await_count == 2


@pytest.mark.asyncio
async def test_irrigation_followup_uses_crop_from_conversation_context():
    provider = AsyncMock()
    provider.generate_response.return_value = "गेहूँ में सिंचाई का समय उपलब्ध प्रमाण के अनुसार तय करें।"
    retriever = MagicMock()
    retriever.search.return_value = _evidence("Wheat first irrigation should follow crop stage and soil moisture.")
    agent = WeatherWaterAgent(provider, retriever)

    result = await agent.get_response(
        "पहली सिंचाई कब करें?",
        context="User: मेरी फसल गेहूँ है\nRAMU: गेहूँ को चयनित फसल माना गया है।",
    )

    assert result["status"] == "ok"
    assert retriever.search.call_args.kwargs["filter_crop"] == "wheat"
