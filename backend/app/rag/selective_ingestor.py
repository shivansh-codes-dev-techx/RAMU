import os
import json
import sys
from pypdf import PdfReader

# Add backend directory to sys.path to resolve 'app' module
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.rag.normalizer import HindiNormalizer
from app.rag.index import InvertedIndex

class SelectiveIngestor:
    def __init__(self, raw_dir: str, index_path: str):
        self.raw_dir = raw_dir
        self.index = InvertedIndex(index_path)
        self.normalizer = HindiNormalizer()
        self.extraction_report = {}

    def ingest_selective(self):
        # Metadata map based on manual inspection of cover pages
        metadata_map = {
            "CRRI_Technology-Bulletin_No-251.pdf": {
                "title": "धान की सीधी बुआई",
                "institution": "ICAR-NRRI",
                "pub_date": "2023",
                "url": "https://nrri.icar.gov.in/",
                "language": "hi"
            },
            # ... add others
        }

        for filename in os.listdir(self.raw_dir):
            if filename.endswith(".pdf"):
                self._process_pdf(os.path.join(self.raw_dir, filename), metadata_map.get(filename, {}))

        self.index.save()
        self._save_report()

    def _process_pdf(self, path, doc_metadata):
        reader = PdfReader(path)
        filename = os.path.basename(path)
        report = {
            "total_pages": len(reader.pages),
            "indexed_pages": 0,
            "excluded_short": [],
            "excluded_corrupted": [],
            "excluded_other": []
        }

        print(f"DEBUG: Processing {filename}, total pages: {len(reader.pages)}")

        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            stripped_text = text.strip()

            # Quality control
            if len(stripped_text) < 50:
                report["excluded_short"].append(i + 1)
                continue

            # Heuristic for corrupted/legacy mojibake
            # Count special characters to detect corrupted pages
            if len(stripped_text) > 50 and (text.count('*') > len(text)/10 or text.count('$') > len(text)/10):
                report["excluded_corrupted"].append(i + 1)
                continue

            doc_id = f"{filename}_p{i+1}"
            metadata = {**doc_metadata, "page": i + 1}
            self.index.add_document(doc_id, text, metadata)
            report["indexed_pages"] += 1

        self.extraction_report[filename] = report


    def _save_report(self):
        report_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "ingestion_quality_report.json")
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(self.extraction_report, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
        # Adjust path relative to backend directory
        # The script is in C:\...\RAMU\backend\app\rag\
        # base_dir should be C:\...\RAMU\
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

        # The script is in C:\...\RAMU\backend\app\rag\
        # base_dir should be C:\...\RAMU\
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

        # raw_dir is C:\...\RAMU\agricultural_data\raw\
        # Let's use os.path.join and verify it
        raw_dir = os.path.join(base_dir, "agricultural_data", "raw")
        index_path = os.path.join(base_dir, "agricultural_data", "index")

        # Let's print the actual path it is trying to use
        print(f"DEBUG: raw_dir: {raw_dir}")
        print(f"DEBUG: exists: {os.path.exists(raw_dir)}")

        # Verify it can list contents
        if os.path.exists(raw_dir):
            print(f"DEBUG: Files in raw_dir: {os.listdir(raw_dir)}")

        ingestor = SelectiveIngestor(raw_dir, index_path)
        ingestor.ingest_selective()
        print("Ingestion complete. See ingestion_quality_report.json")
