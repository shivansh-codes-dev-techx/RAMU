from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.crop_planning import CropPlanningAgent
from app.agents.sustainable_farming import SustainableFarmingAgent


class SelectiveRetriever:
    def __init__(self, results, assessment):
        self.results = results
        self.assessment = assessment
        self.search = MagicMock(return_value=results)

    def assess_evidence(self, query, results):
        return self.assessment


def _result(text="गेहूँ की बुवाई के लिए नवंबर का समय उपयुक्त है।"):
    return [{"score": 10, "metadata": {"title": "ICAR wheat", "page": 12, "text": text}}]


@pytest.mark.asyncio
async def test_general_crop_question_goes_directly_to_gemini_without_rag():
    provider = AsyncMock()
    provider.generate_response.return_value = "Gemini direct answer"
    retriever = SelectiveRetriever(_result(), "sufficient")

    result = await CropPlanningAgent(provider, retriever).get_response("खेती के बारे में सामान्य जानकारी बताएं")

    assert result["response"] == "Gemini direct answer"
    retriever.search.assert_not_called()
    assert "Source:" not in provider.generate_response.call_args.args[0][0]["content"]


@pytest.mark.asyncio
async def test_relevant_wheat_question_sends_only_sufficient_rag_evidence():
    provider = AsyncMock()
    provider.generate_response.return_value = "Gemini evidence answer"
    retriever = SelectiveRetriever(_result(), "sufficient")

    result = await CropPlanningAgent(provider, retriever).get_response("गेहूँ की बुवाई और किस्म बताएं")

    assert result["response"] == "Gemini evidence answer"
    retriever.search.assert_called_once()
    assert "ICAR wheat" in provider.generate_response.call_args.args[0][0]["content"]
    assert result["sources"][0]["title"] == "ICAR wheat"


@pytest.mark.asyncio
async def test_insufficient_rag_is_not_sent_to_gemini():
    provider = AsyncMock()
    provider.generate_response.return_value = "Gemini direct fallback"
    retriever = SelectiveRetriever(_result("Unrelated document text"), "unknown")

    result = await CropPlanningAgent(provider, retriever).get_response("गेहूँ की किस्म बताएं")

    assert result["response"] == "Gemini direct fallback"
    prompt = provider.generate_response.call_args.args[0][0]["content"]
    assert "Unrelated document text" not in prompt
    assert result["sources"] == []


@pytest.mark.asyncio
async def test_general_sustainable_question_does_not_retrieve_pdf_chunks():
    provider = AsyncMock()
    provider.generate_response.return_value = "Gemini sustainable answer"
    retriever = SelectiveRetriever(_result(), "sufficient")

    result = await SustainableFarmingAgent(provider, retriever).get_response("मेरे खेत के लिए सामान्य सलाह बताएं")

    assert result["response"] == "Gemini sustainable answer"
    retriever.search.assert_not_called()
