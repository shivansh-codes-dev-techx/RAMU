import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from app.rag.build_paragraph_index import infer_document_crop
from app.rag.retriever import Retriever


def test_crri_dsr_document_is_classified_as_rice_not_by_comparison_mentions():
    pages = [
        "धान की सीधी बुआई और DSR तकनीक",
        "धान की सीधी बुआई के लाभ। गेहूँ के साथ फसल चक्र का उल्लेख।",
        "धान में सिंचाई और खरपतवार प्रबंधन।",
    ]
    assert infer_document_crop(pages, "CRRI_Technology-Bulletin_No-251.pdf") == "rice"


def test_rebuilt_crri_chunks_keep_rice_metadata_and_citations():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    with open(os.path.join(root, "agricultural_data", "index", "metadata.json"), encoding="utf-8") as handle:
        metadata = json.load(handle)

    crri = [
        value for key, value in metadata.items()
        if key.startswith("CRRI_Technology-Bulletin_No-251.pdf")
    ]
    assert crri
    assert {item["crop"] for item in crri} == {"rice"}
    assert all(item.get("page") and item.get("chunk_id") for item in crri)


def test_wheat_query_excludes_crri_but_rice_dsr_query_retrieves_it():
    retriever = Retriever()

    wheat_results = retriever.search(
        "बरेली में गेहूँ की बुवाई किस किस्म की तैयारी?",
        top_k=5,
        filter_crop="wheat",
    )
    assert all(
        not result["doc_id"].startswith("CRRI_Technology-Bulletin_No-251.pdf")
        for result in wheat_results
    )

    rice_results = retriever.search(
        "धान की सीधी बुआई DSR सिंचाई और खरपतवार प्रबंधन",
        top_k=5,
        filter_crop="rice",
    )
    assert any(
        result["doc_id"].startswith("CRRI_Technology-Bulletin_No-251.pdf")
        for result in rice_results
    )
