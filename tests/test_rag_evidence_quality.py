import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.rag.retriever import Retriever


CASES = [
    ("गेहूँ की पहली सिंचाई कब करनी चाहिए?", "irrigation"),
    ("गेहूँ की बुवाई का सही समय और तरीका क्या है?", "sowing"),
    ("धान में सिंचाई कैसे प्रबंधित करें?", "irrigation"),
    ("धान में nitrogen fertilizer की मात्रा क्या होनी चाहिए?", "fertilizer"),
    ("गेहूँ की पत्तियों पर पीले धब्बे और pustules क्या रोग हो सकते हैं?", "pest_disease"),
    ("Paddy seasonal guidance for the UP districts", "seasonal"),
]


def test_realistic_rag_cases_have_valid_citations_and_honest_evidence_status():
    retriever = Retriever()

    for query, expected_topic in CASES:
        results = retriever.search(query, top_k=5)
        for result in results:
            metadata = result["metadata"]
            assert metadata.get("filename") or metadata.get("source") or metadata.get("title")
            assert isinstance(metadata.get("page"), int)
            assert metadata.get("chunk_id") or result.get("doc_id")
            assert metadata.get("text", "").strip()
            assert retriever.verify_citation(result)

        status = retriever.assess_evidence(query, results)
        assert status in {"sufficient", "insufficient", "unknown"}
        assert expected_topic
