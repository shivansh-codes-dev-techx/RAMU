import json
import os
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.agents.crop_health import CropHealthAgent
from app.main import app
from app.rag.retriever import Retriever


def _write_mock_index(tmp_path, metadata, chunks):
    index_dir = tmp_path / "agricultural_data" / "index"
    processed_dir = tmp_path / "agricultural_data" / "processed"
    index_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    (index_dir / "index.json").write_text(json.dumps({}), encoding="utf-8")
    (index_dir / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
    (processed_dir / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    return str(index_dir)


def test_rice_query_cannot_retrieve_wheat_or_missing_crop_metadata(tmp_path):
    metadata = {
        "iiwbr_wheat_p1_c1": {
            "crop": "wheat",
            "title": "IIWBR Wheat Advisory",
            "text": "गेहूँ में पीला रतुआ और पत्तियों पर पीले धब्बे का रोग प्रबंधन।",
        },
        "missing_crop_p1_c1": {
            "title": "Unclassified Doc",
            "text": "धान में पत्तियों पर भूरे धब्बे और रोग नियंत्रण।",
        },
        "unknown_crop_p1_c1": {
            "crop": "unknown",
            "title": "Unknown Crop Doc",
            "text": "धान में पत्तियों पर धब्बे और कीट नियंत्रण।",
        },
        "rice_valid_p1_c1": {
            "crop": "rice",
            "title": "CRRI Rice Bulletin",
            "text": "धान में पत्तियों पर भूरे धब्बे और झुलसा रोग के लक्षण व प्रबंधन।",
        },
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))

    rice_results = retriever.search("धान में पत्तियों पर धब्बे रोग", top_k=5, filter_crop="rice")
    assert [r["doc_id"] for r in rice_results] == ["rice_valid_p1_c1"]


def test_wheat_queries_continue_working_with_exact_filter(tmp_path):
    metadata = {
        "iiwbr_wheat_p1_c1": {
            "crop": "wheat",
            "title": "IIWBR Wheat Advisory",
            "text": "गेहूँ में पीला रतुआ रोग और पत्तियों पर धब्बे का प्रबंधन।",
        },
        "rice_valid_p1_c1": {
            "crop": "rice",
            "title": "CRRI Rice Bulletin",
            "text": "धान में भूरा धब्बा रोग नियंत्रण।",
        },
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))

    wheat_results = retriever.search("गेहूँ में पीला रतुआ धब्बे", top_k=5, filter_crop="wheat")
    assert [r["doc_id"] for r in wheat_results] == ["iiwbr_wheat_p1_c1"]


@pytest.mark.asyncio
async def test_generic_yellowing_triggers_clarification_not_diagnosis():
    provider = AsyncMock()
    retriever = MagicMock()
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response("धान की पत्तियाँ पीली पड़ रही हैं")
    assert res["status"] == "clarification"
    assert "धब्बे" in res["response"]
    provider.generate_response.assert_not_called()
    retriever.search.assert_not_called()


@pytest.mark.asyncio
async def test_insufficient_evidence_triggers_clarification_and_kvk():
    provider = AsyncMock()
    retriever = MagicMock()
    retriever.search.return_value = []
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response("धान की पत्तियों पर भूरे धब्बे हैं")
    assert res["status"] == "insufficient_evidence"
    assert "KVK" in res["response"]
    provider.generate_response.assert_not_called()


@pytest.mark.asyncio
async def test_irrelevant_wheat_citation_and_non_health_evidence_rejected():
    provider = AsyncMock()
    retriever = MagicMock()
    retriever.search.return_value = [
        {"metadata": {"crop": "wheat", "title": "IIWBR Wheat", "text": "गेहूँ में रतुआ रोग।"}},
        {"metadata": {"crop": "rice", "title": "Rice Sowing", "text": "धान की रोपाई जून में करें।"}},
    ]
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response("धान की पत्तियों पर भूरे धब्बे हैं")
    assert res["status"] == "insufficient_evidence"
    assert res["sources"] == []
    provider.generate_response.assert_not_called()


@pytest.mark.asyncio
async def test_unsupported_fertilizer_or_pesticide_recommendation_is_prevented():
    provider = AsyncMock()
    provider.generate_response.return_value = "धान में धब्बे के लिए यूरिया और कीटनाशक का छिड़काव करें।"
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {
            "crop": "rice",
            "title": "CRRI Rice Manual",
            "page": 4,
            "text": "धान में पत्तियों पर भूरे धब्बे रोग के संभावित लक्षण हो सकते हैं। खेत की नियमित निगरानी करें।",
        }
    }]
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response("धान की पत्तियों पर भूरे धब्बे हैं")
    assert res["status"] == "insufficient_evidence"
    assert "यूरिया" not in res["response"]
    assert "कीटनाशक" not in res["response"]


@pytest.mark.asyncio
async def test_english_and_gibberish_responses_trigger_hindi_fallback():
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {
            "crop": "rice",
            "title": "CRRI Rice Manual",
            "page": 4,
            "text": "धान में भूरे धब्बे रोग के लक्षण और खेत प्रबंधन।",
        }
    }]

    english_provider = AsyncMock()
    english_provider.generate_response.return_value = "Your rice crop likely has brown spot disease. Please inspect leaves carefully."
    agent_en = CropHealthAgent(english_provider, retriever)
    res_en = await agent_en.get_response("धान की पत्तियों पर भूरे धब्बे हैं")
    assert res_en["status"] == "insufficient_evidence"
    assert "KVK" in res_en["response"]

    gibberish_provider = AsyncMock()
    gibberish_provider.generate_response.return_value = "aaaaaaaaaaaa @@@ ###"
    agent_gib = CropHealthAgent(gibberish_provider, retriever)
    res_gib = await agent_gib.get_response("धान की पत्तियों पर भूरे धब्बे हैं")
    assert res_gib["status"] == "insufficient_evidence"
    assert "KVK" in res_gib["response"]


@pytest.mark.asyncio
async def test_valid_rice_evidence_produces_hindi_answer():
    provider = AsyncMock()
    provider.generate_response.return_value = (
        "धान की पत्तियों पर भूरे धब्बे के संभावित कारण फफूंद रोग या पोषक कमी हो सकते हैं। "
        "सटीक जाँच के लिए अपने नजदीकी KVK से संपर्क करें।"
    )
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {
            "crop": "rice",
            "title": "CRRI Rice Manual",
            "page": 4,
            "text": "धान में भूरे धब्बे रोग के संभावित लक्षण और प्रबंधन।",
        }
    }]
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response("धान की पत्तियों पर भूरे धब्बे हैं")
    assert res["status"] == "ok"
    assert "धान" in res["response"]
    assert res["sources"][0]["title"] == "CRRI Rice Manual"


def test_existing_session_and_chat_endpoints_remain_intact():
    client = TestClient(app)
    session_resp = client.post("/api/v1/sessions")
    assert session_resp.status_code == 201
    data = session_resp.json()
    assert data["session_id"] and data["session_token"]


@pytest.mark.asyncio
async def test_wheat_yellow_spots_and_stripes_without_pustules_asks_clarification():
    query = "मेरे गेहूँ की पत्तियों पर पीले रंग के छोटे-छोटे धब्बे और धारियाँ दिखाई दे रही हैं। क्या करूँ?"
    provider = AsyncMock()
    retriever = MagicMock()
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response(query)
    assert res["status"] == "clarification"
    assert "पीले-नारंगी पाउडर जैसे फफोले" in res["response"]
    assert "फोटो" in res["response"]
    assert "KVK" in res["response"]
    assert "पॉड रस्ट" not in res["response"]
    provider.generate_response.assert_not_called()
    retriever.search.assert_not_called()


@pytest.mark.asyncio
async def test_wheat_query_rejects_english_intro_chickpea_pod_rust_and_repetitive_hindi():
    query = "मेरे गेहूँ की पत्तियों पर पीले-नारंगी पाउडर जैसे फफोले और धारियाँ दिखाई दे रही हैं। क्या करूँ?"
    malformed_response = (
        "Based on the available documents, here is the information: "
        "पत्तियों पर पीले धब्बे और धारियाँ पॉड रस्ट (पीला रस्ट) के संभावित लक्षण हो सकते हैं। "
        "चने की फसल में भी पीलेपन और उकठा के लक्षण दिखते हैं। "
        "कृपया जाँच करें। कृपया जाँच करें। कृपया जाँच करें। "
        "गेहूँ में ध्यान रखें ध्यान रखें ध्यान रखें ध्यान रखें।"
    )
    provider = AsyncMock()
    provider.generate_response.return_value = malformed_response
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {
            "crop": "wheat",
            "title": "IIWBR Wheat Advisory",
            "page": 1,
            "text": "गेहूँ की पत्तियों पर पीला रतुआ या धब्बे दिखने पर संभावित रोग की जाँच KVK से कराएं।",
        }
    }]
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response(query)
    assert res["status"] == "insufficient_evidence"
    assert "Based on" not in res["response"]
    assert "पॉड रस्ट" not in res["response"]
    assert "चने" not in res["response"]
    assert "KVK" in res["response"]
    assert provider.generate_response.call_count == 2


@pytest.mark.asyncio
async def test_wheat_yellow_rust_rejects_pod_rust_synonym_alone():
    query = "गेहूँ की पत्तियों पर धारियों में पीले-नारंगी पाउडर जैसे फफोले दिख रहे हैं।"
    provider = AsyncMock()
    provider.generate_response.return_value = (
        "पत्तियों पर पीले धब्बे और धारियाँ पॉड रस्ट (पीला रस्ट) के संभावित लक्षण हो सकते हैं।"
    )
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {
            "crop": "wheat",
            "title": "IIWBR Wheat Advisory",
            "page": 1,
            "text": "गेहूँ की पत्तियों पर पीला रतुआ (Yellow Rust) रोग के संभावित लक्षण हो सकते हैं।",
        }
    }]
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response(query)
    assert res["status"] == "insufficient_evidence"
    assert "पॉड रस्ट" not in res["response"]
    assert "KVK" in res["response"]
    assert provider.generate_response.call_count == 2


@pytest.mark.asyncio
async def test_wheat_yellow_rust_accepts_correct_hindi_terminology():
    query = "गेहूँ की पत्तियों पर धारियों में पीले-नारंगी पाउडर जैसे फफोले दिख रहे हैं।"
    provider = AsyncMock()
    provider.generate_response.return_value = (
        "गेहूँ की पत्तियों पर धारियों में पीले-नारंगी पाउडर जैसे फफोले पीला रतुआ (Yellow Rust / Stripe Rust) के संभावित लक्षण हो सकते हैं। "
        "कृपया प्रभावित पत्ती की साफ़ फोटो दिखाएँ और पक्की पुष्टि के लिए अपने नजदीकी KVK से संपर्क करें।"
    )
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {
            "crop": "wheat",
            "title": "IIWBR Wheat Advisory",
            "page": 1,
            "text": "गेहूँ की पत्तियों पर पीला रतुआ रोग के लक्षण धारियों में पीले-नारंगी पाउडर जैसे फफोले हो सकते हैं।",
        }
    }]
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response(query)
    assert res["status"] == "ok"
    assert "पीला रतुआ (Yellow Rust / Stripe Rust)" in res["response"]
    assert "पॉड रस्ट" not in res["response"]


@pytest.mark.asyncio
async def test_wheat_query_on_active_index_returns_safe_hindi_or_clarification():
    query = "मेरे गेहूँ की पत्तियों पर पीले रंग के छोटे-छोटे धब्बे और धारियाँ दिखाई दे रही हैं। क्या करूँ?"
    provider = AsyncMock()
    retriever = Retriever()
    agent = CropHealthAgent(provider, retriever)

    res = await agent.get_response(query)
    assert res["status"] == "clarification"
    assert "KVK" in res["response"]
    assert "पॉड रस्ट" not in res["response"]
    assert "चना" not in res["response"] and "चने" not in res["response"]


@pytest.mark.asyncio
async def test_hindi_words_containing_chana_substring_not_false_positive():
    query = "गेहूँ की पत्तियों पर धारियों में पीले-नारंगी पाउडर जैसे फफोले दिख रहे हैं।"
    provider = AsyncMock()
    provider.generate_response.return_value = (
        "गेहूँ की इस स्थिति में घबराएं नहीं, सही सूचना के लिए पत्ती की जाँच करें और रोग से बचना आवश्यक है। "
        "पक्की पुष्टि के लिए अपने नजदीकी KVK से संपर्क करें।"
    )
    retriever = MagicMock()
    retriever.search.return_value = [{
        "metadata": {
            "crop": "wheat",
            "title": "IIWBR Wheat Advisory",
            "page": 1,
            "text": "गेहूँ की पत्तियों पर पीले-नारंगी पाउडर जैसे फफोले पीला रतुआ रोग के लक्षण हो सकते हैं।",
        }
    }]
    agent = CropHealthAgent(provider, retriever)
    res = await agent.get_response(query)
    assert res["status"] == "ok"
    assert "सूचना" in res["response"]
    assert "बचना" in res["response"]


def test_extract_crop_uses_word_boundaries_for_english_and_preserves_hindi():
    from app.agents.crop_health import _OTHER_CROPS

    agent = CropHealthAgent(AsyncMock(), MagicMock())
    assert agent._extract_crop("What is the market price today?") is None
    assert agent._extract_crop("buckwheat leaf spot") is None
    assert agent._extract_crop("rice leaf spot") == "rice"
    assert agent._extract_crop("wheat yellow rust") == "wheat"
    assert agent._extract_crop("गेहूँ में पीले धब्बे") == "wheat"
    assert agent._extract_crop("धान की पत्ती पर धब्बे") == "rice"

    assert "maize" in _OTHER_CROPS
    assert "sugarcane" in _OTHER_CROPS
    assert "maze" not in _OTHER_CROPS
    assert "sugarcan" not in _OTHER_CROPS
