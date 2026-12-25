import json
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.agents.crop_planning import CropPlanningAgent
from app.agents.sustainable_farming import SustainableFarmingAgent
from app.rag.retriever import Retriever
from app.services.data_hub import DataIntegrationHub
from app.services.rag_service import RAGService


def _write_mock_index(tmp_path, metadata, chunks):
    index_dir = tmp_path / "agricultural_data" / "index"
    processed_dir = tmp_path / "agricultural_data" / "processed"
    index_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    (index_dir / "index.json").write_text(json.dumps({}), encoding="utf-8")
    (index_dir / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
    (processed_dir / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    return str(index_dir)


def test_missing_region_metadata_does_not_discard_evidence_or_invent_region(tmp_path):
    metadata = {
        "wheat_doc_p1_c1": {
            "crop": "wheat",
            "title": "Wheat Advisory",
            "text": "गेहूँ की बुवाई नवंबर के पहले पखवाड़े में करना उपयुक्त है।",
        },
        "rice_doc_p1_c1": {
            "crop": "rice",
            "title": "Rice Advisory",
            "text": "धान की रोपाई मानसून की शुरुआत में करें।",
        },
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    index_path = _write_mock_index(tmp_path, metadata, chunks)

    retriever = Retriever(index_path=index_path)
    assert retriever.has_region_metadata is False

    results = retriever.search("पश्चिमी उत्तर प्रदेश में गेहूँ की बुवाई", filter_crop="wheat", filter_region="WesternUP")
    assert len(results) == 1
    assert results[0]["doc_id"] == "wheat_doc_p1_c1"
    assert results[0]["region_filter_applied"] is False
    assert results[0]["metadata"].get("region") is None


@pytest.mark.asyncio
async def test_crop_planning_agent_discloses_non_regional_provenance_when_region_missing(tmp_path):
    metadata = {
        "wheat_doc_p1_c1": {
            "crop": "wheat",
            "title": "General Wheat Advisory",
            "page": 1,
            "text": "गेहूँ की बुवाई समय पर करने से अच्छी उपज मिलती है।",
        }
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))

    captured_messages = []

    class FakeProvider:
        async def generate_response(self, messages, **kwargs):
            captured_messages.extend(messages)
            return "गेहूँ की बुवाई समय पर करें।"

    agent = CropPlanningAgent(FakeProvider(), retriever)
    result = await agent.get_response("पश्चिमी उत्तर प्रदेश में गेहूँ की बुवाई कब करें?")
    assert result["status"] == "ok"
    system_prompt = captured_messages[0]["content"]
    assert "क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है" in system_prompt


def test_strict_regional_isolation_when_region_metadata_exists(tmp_path):
    metadata = {
        "western_up_doc_p1_c1": {
            "crop": "wheat",
            "region": "WesternUP",
            "text": "पश्चिमी उत्तर प्रदेश में गेहूँ की बुवाई का समय।",
        },
        "central_up_doc_p1_c1": {
            "crop": "wheat",
            "region": "CentralUP",
            "text": "कानपुर क्षेत्र में गेहूँ की बुवाई का समय।",
        },
        "paddy_western_doc_p1_c1": {
            "crop": "rice",
            "region": "WesternUP",
            "text": "पश्चिमी उत्तर प्रदेश में धान की बुवाई।",
        },
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))
    assert retriever.has_region_metadata is True

    western = retriever.search("गेहूँ की बुवाई", filter_crop="wheat", filter_region="WesternUP")
    assert [item["doc_id"] for item in western] == ["western_up_doc_p1_c1"]
    assert western[0]["region_filter_applied"] is True

    central = retriever.search("गेहूँ की बुवाई", filter_crop="wheat", filter_region="CentralUP")
    assert [item["doc_id"] for item in central] == ["central_up_doc_p1_c1"]


def test_doc_index_mapping_and_ranking_equivalence():
    retriever = Retriever()
    for doc_id in retriever.corpus_doc_ids:
        assert retriever._doc_index_by_id[doc_id] == retriever.doc_ids.index(doc_id)

    query = "गेहूँ की पहली सिंचाई कब करनी चाहिए?"
    fast_results = retriever.search(query, top_k=5, filter_crop="wheat")
    assert fast_results

    # Verify scores match direct BM25 evaluation on the underlying doc_ids.index() position
    expanded = retriever.dictionary.expand_query(query)
    query_tokens = retriever.normalizer.normalize(expanded).split()
    for term in query.lower().split():
        norm = retriever.normalizer.normalize(term)
        if norm:
            query_tokens.append(norm)
    for topic in retriever.diagnostics.detect_query_topic(query):
        kw = retriever.diagnostics.topic_keywords[topic]
        for word in kw["hindi"] + kw["english"]:
            norm = retriever.normalizer.normalize(word)
            if norm:
                query_tokens.append(norm)

    for item in fast_results:
        expected_idx = retriever.doc_ids.index(item["doc_id"])
        expected_score = retriever.bm25.score(query_tokens, retriever.corpus[expected_idx])
        assert item["score"] == pytest.approx(expected_score)


def test_crop_filtering_and_relevance_preserved(tmp_path):
    metadata = {
        "wheat_1_p1_c1": {
            "crop": "wheat",
            "title": "Wheat Guide",
            "text": "गेहूँ में पहली सिंचाई 20-25 दिन पर करें।",
        },
        "rice_1_p1_c1": {
            "crop": "rice",
            "title": "Rice Guide",
            "text": "धान में सिंचाई प्रबंधन और रोपाई।",
        },
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))

    wheat_res = retriever.search("सिंचाई", filter_crop="wheat")
    assert [r["doc_id"] for r in wheat_res] == ["wheat_1_p1_c1"]

    rice_res = retriever.search("सिंचाई", filter_crop="rice")
    assert [r["doc_id"] for r in rice_res] == ["rice_1_p1_c1"]


@pytest.mark.asyncio
async def test_sustainable_farming_agent_discloses_non_regional_provenance(tmp_path):
    metadata = {
        "wheat_soil_p1_c1": {
            "crop": "wheat",
            "title": "General Soil Health Advisory",
            "page": 1,
            "text": "गेहूँ के अवशेष प्रबंधन और मृदा स्वास्थ्य के लिए मल्चिंग अपनाएं।",
        }
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))

    captured_messages = []

    class FakeProvider:
        async def generate_response(self, messages, **kwargs):
            captured_messages.extend(messages)
            return "अवशेष प्रबंधन के लिए मल्चिंग अपनाएं।"

    agent = SustainableFarmingAgent(FakeProvider(), retriever)
    result = await agent.get_response("पश्चिमी उत्तर प्रदेश में गेहूँ के अवशेष प्रबंधन और मिट्टी स्वास्थ्य के उपाय बताएं।")
    assert result["status"] == "ok"
    assert "क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है" in captured_messages[0]["content"]


@pytest.mark.asyncio
async def test_rag_service_and_data_hub_propagate_region_filter_status(tmp_path):
    metadata = {
        "wheat_doc_p1_c1": {
            "crop": "wheat",
            "title": "General Wheat Guide",
            "page": 1,
            "text": "गेहूँ की बुवाई समय पर करें।",
        }
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))

    captured_messages = []

    class FakeProvider:
        async def generate_response(self, messages, **kwargs):
            captured_messages.extend(messages)
            return "गेहूँ की बुवाई समय पर करें।"

    service = RAGService(FakeProvider())
    service.retriever = retriever
    service_res = await service.get_response("पश्चिमी उत्तर प्रदेश में गेहूँ की बुवाई कब करें?")
    assert service_res["response"] == "गेहूँ की बुवाई समय पर करें।"
    assert len(service_res["sources"]) == 1
    assert "क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है" in captured_messages[0].content

    hub = DataIntegrationHub(retriever)
    hub_res = hub.get_knowledge("गेहूँ की बुवाई", crop="wheat", region="WesternUP")
    assert hub_res["status"] == "available"
    assert hub_res["region_filter_applied"] is False


def test_duplicate_and_missing_doc_ids_handled_safely(tmp_path):
    metadata = {
        "doc_a_p1_c1": {
            "crop": "wheat",
            "title": "Wheat A",
            "text": "गेहूँ की बुवाई का सही समय नवंबर है।",
        }
    }
    chunks = {doc_id: item["text"] for doc_id, item in metadata.items()}
    retriever = Retriever(index_path=_write_mock_index(tmp_path, metadata, chunks))

    # Simulate duplicate doc_ids (preserving first occurrence) and a missing doc_id in corpus_doc_ids
    retriever.doc_ids = ["doc_a_p1_c1", "doc_a_p1_c1"]
    retriever.corpus = [retriever.corpus[0], ["unrelated"]]
    retriever._doc_index_by_id = {}
    for idx, doc_id in enumerate(retriever.doc_ids):
        retriever._doc_index_by_id.setdefault(doc_id, idx)
    assert retriever._doc_index_by_id["doc_a_p1_c1"] == 0

    retriever.corpus_doc_ids = ["missing_doc_id", "doc_a_p1_c1"]
    results = retriever.search("गेहूँ की बुवाई", filter_crop="wheat")
    assert [r["doc_id"] for r in results] == ["doc_a_p1_c1"]
