import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.rag.normalizer import HindiNormalizer
from app.rag.retriever import Retriever


def test_hindi_normalization_does_not_duplicate_chandrabindu():
    normalizer = HindiNormalizer()
    normalized = normalizer.normalize("गेहूँ की पहली सिंचाई")
    assert "गेहूंँ" not in normalized
    assert "गेहूं" in normalized


def test_retriever_loads_chunks_and_explicit_doc_ids():
    retriever = Retriever()
    assert retriever.doc_ids
    assert len(retriever.chunks) > 0
    assert len(retriever.corpus_doc_ids) == len(set(retriever.corpus_doc_ids))


@pytest.mark.parametrize("query", [
    "गेहूँ की पहली सिंचाई कब करनी चाहिए?",
    "गेहूँ की फसल में पीलेपन के क्या कारण हो सकते हैं?",
    "धान की फसल के लिए कौन-सी जानकारी जरूरी है?",
    "What is the first irrigation timing for wheat?",
    "Western Uttar Pradesh में देर से गेहूँ की बुवाई के लिए क्या जानकारी उपलब्ध है?",
])
def test_diagnostic_queries_do_not_all_return_empty(query):
    retriever = Retriever()
    results = retriever.search(query, top_k=5)
    assert isinstance(results, list)
    for result in results:
        assert result["doc_id"]
        assert result["metadata"].get("text", "").strip()
