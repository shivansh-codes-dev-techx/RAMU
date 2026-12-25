import json
from pathlib import Path
from app.rag.retriever import Retriever

# Mock setup for isolation test
def setup_mock_data(test_dir):
    index_dir = Path(test_dir) / "agricultural_data" / "index"
    index_dir.mkdir(parents=True, exist_ok=True)

    # Metadata with explicit regions
    metadata = {
        "western_up_doc": {"crop": "wheat", "region": "WesternUP", "text": "Western UP wheat sowing window..."},
        "kanpur_doc": {"crop": "wheat", "region": "CentralUP", "text": "Kanpur wheat sowing window..."},
        "paddy_doc": {"crop": "rice", "region": "WesternUP", "text": "Western UP paddy sowing window..."}
    }
    with open(index_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f)
    with open(index_dir / "index.json", "w", encoding="utf-8") as f:
        json.dump({}, f)

    processed_dir = Path(test_dir) / "agricultural_data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    chunks = {
        "western_up_doc": "Western UP wheat sowing window...",
        "kanpur_doc": "Kanpur wheat sowing window...",
        "paddy_doc": "Western UP paddy sowing window..."
    }
    with open(processed_dir / "chunks.json", "w", encoding="utf-8") as f:
        json.dump(chunks, f)

    return str(index_dir)

def run_tests():
    test_base = Path("test_base_western_up")
    index_path = setup_mock_data(test_base)
    retriever = Retriever(index_path=index_path)

    print("--- Running Western UP Isolation Tests ---")

    # 1. Wheat in Western UP should NOT return Kanpur or paddy
    res = retriever.search("गेहूँ", filter_crop="wheat", filter_region="WesternUP")
    ids = [r["doc_id"] for r in res]
    print(f"Test 1: Western UP Wheat Query: {ids}")
    assert "western_up_doc" in ids
    assert "kanpur_doc" not in ids
    assert "paddy_doc" not in ids

    # 2. Kanpur Wheat should NOT return Western UP wheat
    res = retriever.search("गेहूँ", filter_crop="wheat", filter_region="CentralUP")
    ids = [r["doc_id"] for r in res]
    print(f"Test 2: Kanpur Wheat Query: {ids}")
    assert "kanpur_doc" in ids
    assert "western_up_doc" not in ids
    assert "paddy_doc" not in ids

    import shutil
    shutil.rmtree(test_base)
    print("All tests passed.")

if __name__ == "__main__":
    run_tests()
