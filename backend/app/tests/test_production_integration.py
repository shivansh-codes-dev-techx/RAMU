import os
import json
import shutil
from pathlib import Path
from app.rag.retriever import Retriever

# Create minimal directory structure for Retriever
def setup_mock_data(test_dir):
    index_dir = os.path.join(test_dir, "agricultural_data", "index")
    os.makedirs(index_dir, exist_ok=True)

    # Metadata
    metadata = {
        "wheat_doc": {"crop": "wheat", "region": "CentralUP", "text": "गेहूँ की पहली सिंचाई 20-25 दिन में करें"},
        "paddy_doc": {"crop": "rice", "region": "CentralUP", "text": "धान की सिंचाई का तरीका"}
    }

    # Index (minimal - just to satisfy the code's checks)
    # The Retriever loads index.json and metadata.json
    with open(os.path.join(index_dir, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f)
    with open(os.path.join(index_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump({}, f)

    # Chunks cache (Retriever looks for this to build corpus)
    processed_dir = os.path.join(test_dir, "agricultural_data", "processed")
    os.makedirs(processed_dir, exist_ok=True)
    chunks = {
        "wheat_doc": "गेहूँ की पहली सिंचाई 20-25 दिन में करें",
        "paddy_doc": "धान की सिंचाई का तरीका"
    }
    with open(os.path.join(processed_dir, "chunks.json"), "w", encoding="utf-8") as f:
        json.dump(chunks, f)

    return index_dir

def run_production_tests():
    test_base = Path("test_base")
    index_path = setup_mock_data(test_base)

    # Instantiate Retriever pointing to our mock index
    retriever = Retriever(index_path=index_path)

    print("--- Running End-to-End Filtering Integration Tests ---")

    # Test 1: Wheat query retrieves wheat, not paddy
    res = retriever.search("गेहूँ", filter_crop="wheat")
    wheat_ids = [r["doc_id"] for r in res]
    print(f"Wheat query (wheat filter) retrieved: {wheat_ids}")
    assert "wheat_doc" in wheat_ids and "paddy_doc" not in wheat_ids

    # Test 2: Paddy query retrieves paddy, not wheat
    res = retriever.search("धान", filter_crop="rice")
    paddy_ids = [r["doc_id"] for r in res]
    print(f"Paddy query (rice filter) retrieved: {paddy_ids}")
    assert "paddy_doc" in paddy_ids and "wheat_doc" not in wheat_ids

    shutil.rmtree(test_base)
    print("All production integration tests passed.")

if __name__ == "__main__":
    run_production_tests()
