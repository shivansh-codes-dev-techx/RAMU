import json
import re
import shutil
from collections import Counter
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader

from app.rag.normalizer import HindiNormalizer


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def repeated_lines(pages):
    counts = Counter()
    for page_text in pages:
        lines = {
            re.sub(r"\s+", " ", line).strip()
            for line in page_text.splitlines()
            if 2 < len(line.strip()) < 120
        }
        counts.update(lines)
    threshold = max(3, len(pages) // 3)
    return {line for line, count in counts.items() if count >= threshold}


def split_paragraphs(page_text: str, repeated):
    cleaned_lines = []
    for line in page_text.splitlines():
        normalized = re.sub(r"\s+", " ", line).strip()
        if normalized and normalized not in repeated:
            cleaned_lines.append(normalized)

    text = "\n".join(cleaned_lines)
    blocks = [re.sub(r"\s+", " ", block).strip() for block in re.split(r"\n\s*\n", text) if block.strip()]
    if len(blocks) <= 1:
        blocks = []
        current = []
        for line in cleaned_lines:
            current.append(line)
            joined = " ".join(current)
            if len(joined) >= 700:
                blocks.append(joined)
                current = []
        if current:
            blocks.append(" ".join(current))

    paragraphs = []
    for block in blocks:
        if len(block) >= 30:
            paragraphs.append(block)
    return paragraphs


def infer_document_crop(page_texts, filename: str):
    filename_lower = filename.lower()
    title = " ".join(page_texts[:2])[:5000].lower()
    combined = " ".join(page_texts).lower()

    filename_wheat = any(term in filename_lower for term in ("wheat", "गेहूं", "गेहूँ", "गेहू"))
    filename_rice = any(term in filename_lower for term in ("paddy", "rice", "धान"))
    if filename_wheat and not filename_rice:
        return "wheat"
    if filename_rice and not filename_wheat:
        return "rice"

    def term_count(text, pattern):
        return len(re.findall(pattern, text, flags=re.IGNORECASE))

    title_wheat = term_count(title, r"wheat|गेहूं|गेहूँ|गेहू")
    title_rice = term_count(title, r"paddy|rice|धान")
    if title_rice >= 2 and title_rice >= title_wheat * 2:
        return "rice"
    if title_wheat >= 2 and title_wheat >= title_rice * 2:
        return "wheat"

    wheat_score = term_count(combined, r"wheat|गेहूं|गेहूँ|गेहू")
    rice_score = term_count(combined, r"paddy|rice|धान")
    if rice_score >= 8 and rice_score >= wheat_score * 3:
        return "rice"
    if wheat_score >= 8 and wheat_score >= rice_score * 3:
        return "wheat"
    return "unknown"


def build():
    root = project_root()
    raw_root = root / "agricultural_data" / "raw"
    index_root = root / "agricultural_data" / "index"
    processed_root = root / "agricultural_data" / "processed"
    processed_root.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(raw_root.rglob("*.pdf"))
    chunks = {}
    metadata = {}
    normalizer = HindiNormalizer()
    inverted = {}

    for pdf_path in pdfs:
        reader = PdfReader(str(pdf_path))
        page_texts = [page.extract_text() or "" for page in reader.pages]
        document_crop = infer_document_crop(page_texts, pdf_path.name)
        repeated = repeated_lines(page_texts)
        for page_number, page_text in enumerate(page_texts, start=1):
            paragraphs = split_paragraphs(page_text, repeated)
            for chunk_number, paragraph in enumerate(paragraphs, start=1):
                doc_id = f"{pdf_path.name}_p{page_number}_c{chunk_number}"
                chunks[doc_id] = paragraph
                metadata[doc_id] = {
                    "title": pdf_path.name,
                    "source": pdf_path.name,
                    "filename": pdf_path.name,
                    "page": page_number,
                    "chunk_id": doc_id,
                    "chunk_number": chunk_number,
                    "crop": document_crop,
                    "text": paragraph,
                }
                for term in set(normalizer.normalize(paragraph).split()):
                    inverted.setdefault(term, {})[doc_id] = normalizer.normalize(paragraph).split().count(term)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_root = root / "agricultural_data" / "index_backup" / f"paragraph_chunk_{stamp}"
    backup_root.mkdir(parents=True, exist_ok=False)
    for name in ("index.json", "metadata.json"):
        source = index_root / name
        if source.exists():
            shutil.copy2(source, backup_root / name)

    index_root.mkdir(parents=True, exist_ok=True)
    temp_index = index_root / "index.json.tmp"
    temp_metadata = index_root / "metadata.json.tmp"
    temp_chunks = processed_root / "chunks.json.tmp"
    temp_index.write_text(json.dumps(inverted, ensure_ascii=False), encoding="utf-8")
    temp_metadata.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
    temp_chunks.write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    temp_index.replace(index_root / "index.json")
    temp_metadata.replace(index_root / "metadata.json")
    temp_chunks.replace(processed_root / "chunks.json")

    return len(chunks), len(metadata), backup_root


if __name__ == "__main__":
    print(build())
