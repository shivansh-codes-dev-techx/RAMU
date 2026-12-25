import pytest
from app.rag.normalizer import HindiNormalizer
from app.rag.index import InvertedIndex
from app.rag.bm25 import BM25

def test_normalizer():
    norm = HindiNormalizer()
    assert norm.normalize("गेहूँ") == "गेहूं"
    assert norm.normalize("धान") == "धान"

def test_index_and_bm25():
    index = InvertedIndex(index_path="tests/index_test/")
    index.add_document("doc1", "गेहूं की खेती", {"crop": "wheat"})
    index.add_document("doc2", "धान की खेती", {"crop": "paddy"})
    index.save()

    bm25 = BM25(index.corpus)
    query = ["गेहूं"]
    scores = {doc_id: bm25.score(query, tokens) for doc_id, tokens in zip(["doc1", "doc2"], index.corpus)}

    assert scores["doc1"] > scores["doc2"]
