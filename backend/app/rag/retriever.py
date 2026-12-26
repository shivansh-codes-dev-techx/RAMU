import json
import logging
import os
import re
from pathlib import Path
from typing import List, Dict, Optional
from pypdf import PdfReader
from app.rag.index import InvertedIndex
from app.rag.bm25 import BM25
from app.rag.normalizer import HindiNormalizer
from app.rag.agricultural_dictionary import AgriculturalDictionary
from app.rag.corpus_diagnostics import CorpusCoverageDiagnostics

logger = logging.getLogger(__name__)

class Retriever:
    def __init__(self, index_path: str = None):
        if index_path is None:
            # Resolve relative to project root (up 3 levels from backend/app/rag)
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.index_path = os.path.join(project_root, "agricultural_data", "index")
        else:
            self.index_path = index_path
        self.normalizer = HindiNormalizer()
        self.dictionary = AgriculturalDictionary()
        self.index_data = {}
        self.metadata = {}
        self.corpus = []
        self.doc_ids = []
        self.chunks = {}
        self._load_index()
        non_empty_corpus = [tokens for tokens in self.corpus if tokens]
        self.bm25 = BM25(non_empty_corpus) if non_empty_corpus else None
        self.corpus_doc_ids = [doc_id for doc_id, tokens in zip(self.doc_ids, self.corpus) if tokens]
        self._doc_index_by_id = {}
        for idx, doc_id in enumerate(self.doc_ids):
            self._doc_index_by_id.setdefault(doc_id, idx)
        self.has_region_metadata = any(
            isinstance(meta, dict) and bool(str(meta.get("region") or "").strip())
            for meta in self.metadata.values()
        )

        # Initialize corpus diagnostics
        self.diagnostics = CorpusCoverageDiagnostics(self.metadata, self.corpus_doc_ids)

    def _load_index(self):
        index_file = os.path.join(self.index_path, "index.json")
        meta_file = os.path.join(self.index_path, "metadata.json")
        if os.path.exists(index_file) and os.path.exists(meta_file):
            with open(index_file, "r", encoding="utf-8") as f:
                self.index_data = json.load(f)
            with open(meta_file, "r", encoding="utf-8") as f:
                self.metadata = json.load(f)
            project_root = Path(self.index_path).parent.parent
            raw_root = project_root / "agricultural_data" / "raw"
            pdf_files = list(raw_root.rglob("*.pdf")) if raw_root.exists() else []
            pdf_by_name = {pdf.name: pdf for pdf in pdf_files}

            self.doc_ids = list(self.metadata.keys())
            corpus = []
            cache_file = project_root / "agricultural_data" / "processed" / "chunks.json"
            cache = {}
            if cache_file.exists():
                try:
                    with open(cache_file, "r", encoding="utf-8") as handle:
                        cache = json.load(handle)
                except (OSError, json.JSONDecodeError):
                    cache = {}
            for doc_id in self.doc_ids:
                filename, page_text = self._split_doc_id(doc_id)
                pdf_path = pdf_by_name.get(filename)
                text = cache.get(doc_id, "")
                if not text and pdf_path:
                    try:
                        reader = PdfReader(str(pdf_path))
                        page_number = int(page_text)
                        if 1 <= page_number <= len(reader.pages):
                            text = reader.pages[page_number - 1].extract_text() or ""
                    except (OSError, ValueError, IndexError):
                        text = ""

                normalized = self.normalizer.normalize(text)
                tokens = normalized.split()
                corpus.append(tokens)
                if text.strip():
                    self.chunks[doc_id] = text.strip()
                    metadata = dict(self.metadata.get(doc_id, {}))
                    metadata.setdefault("title", filename)
                    metadata.setdefault("source", filename)
                    metadata.setdefault("filename", filename)
                    if "page" not in metadata:
                        try:
                            metadata["page"] = int(page_text)
                        except (TypeError, ValueError):
                            metadata["page"] = 1
                    metadata.setdefault("chunk_id", doc_id)
                    metadata["text"] = text.strip()
                    self.metadata[doc_id] = metadata

            self.corpus = corpus

    @staticmethod
    def _split_doc_id(doc_id: str):
        if "_p" not in doc_id:
            return doc_id, "1"
        match = re.match(r"^(.*)_p(\d+)(?:_c\d+)?$", doc_id)
        if match:
            return match.group(1), match.group(2)
        filename, page = doc_id.rsplit("_p", 1)
        return filename, page

    def search(self, query: str, top_k: int = 3, threshold: float = 0.0, filter_crop: Optional[str] = None, filter_region: Optional[str] = None) -> List[Dict]:
        if not self.bm25:
            return []

        # Expand query with English agricultural terms
        expanded_query_str = self.dictionary.expand_query(query)

        # Boost original terms and detected topic/crop keywords
        original_terms = query.lower().split()
        expanded_terms = self.normalizer.normalize(expanded_query_str).split()

        # Final query tokens for BM25
        # We give 2x weight to original terms and detected topics
        final_query_tokens = []
        final_query_tokens.extend(expanded_terms) # Base expansion

        # Add original terms again to boost them
        for term in original_terms:
            normalized_term = self.normalizer.normalize(term)
            if normalized_term:
                final_query_tokens.append(normalized_term)

        # Add topic keywords again if present in query
        query_topics = self.diagnostics.detect_query_topic(query)
        for topic in query_topics:
            keywords = self.diagnostics.topic_keywords[topic]
            # Add Hindi and English keywords for the detected topic to the query
            for kw in keywords["hindi"] + keywords["english"]:
                normalized_kw = self.normalizer.normalize(kw)
                if normalized_kw:
                    final_query_tokens.append(normalized_kw)

        detected_crop = self.dictionary.detect_crop(query)
        effective_filter_crop = filter_crop or detected_crop or None
        enforce_region_filter = bool(filter_region and self.has_region_metadata)
        effective_crop_query = query if self.dictionary.detect_crop(query) else (filter_crop or query)
        scores = {}
        for doc_id in self.corpus_doc_ids:
            # Metadata filtering
            meta = self.metadata.get(doc_id, {})
            if effective_filter_crop:
                doc_crop = str(meta.get("crop") or "").strip().lower()
                if doc_crop not in ("", "unknown") and doc_crop != effective_filter_crop:
                    continue
            if enforce_region_filter and meta.get("region") != filter_region:
                continue

            index = self._doc_index_by_id.get(doc_id)
            if index is None or index >= len(self.corpus):
                continue
            score = self.bm25.score(final_query_tokens, self.corpus[index])

            # Crop-relevance validation: filter out documents that don't match query crop
            if score > threshold:
                doc_text = meta.get("text", "")
                doc_title = meta.get("title", "")

                # Crop relevance validation
                if not self.dictionary.validate_crop_relevance(effective_crop_query, doc_text, doc_title):
                    continue

                # Topic relevance validation: ensure doc contains at least one topic keyword
                # if the query contains topic keywords
                if query_topics:
                    doc_text_lower = doc_text.lower()
                    doc_has_topic = False
                    for topic in query_topics:
                        keywords = self.diagnostics.topic_keywords[topic]
                        if any(kw in doc_text_lower for kw in keywords["hindi"] + keywords["english"]):
                            doc_has_topic = True
                            break
                    if not doc_has_topic:
                        continue

                scores[doc_id] = score

        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        results = []
        seen_texts = set()
        for doc_id, score in sorted_docs:
            meta = self.metadata.get(doc_id)
            text = meta.get("text", "").strip()
            # Simple deduplication based on first 150 characters of normalized text
            text_sig = self.normalizer.normalize(text)[:150]
            if text_sig in seen_texts:
                continue
            seen_texts.add(text_sig)

            results.append({
                "doc_id": doc_id,
                "score": score,
                "metadata": meta,
                "region_filter_applied": enforce_region_filter if filter_region else None,
            })
            if len(results) >= top_k:
                break

        logger.info(
            "rag_retrieval",
            extra={
                "query": query,
                "filter_crop": effective_filter_crop,
                "filter_region": filter_region,
                "retrieved_chunk_ids": [r["doc_id"] for r in results],
                "document_names": [
                    r["metadata"].get("filename") or r["metadata"].get("title") or r["metadata"].get("source")
                    for r in results
                ],
                "crop_metadata": [r["metadata"].get("crop") for r in results],
            },
        )
        return results

    def diagnose_query(self, query: str) -> Dict:
        """
        Diagnose corpus coverage for a query.

        Returns diagnosis including:
        - Detected crop and topics
        - Whether sufficient evidence exists
        - Evidence counts per topic
        - Recommendation for handling the query

        Args:
            query: Query string

        Returns:
            Dict with diagnosis information
        """
        return self.diagnostics.diagnose_query_coverage(query)

    def get_coverage_summary(self) -> Dict:
        """
        Get summary of corpus coverage across all crops and topics.

        Returns:
            Dict with coverage counts
        """
        return self.diagnostics.get_coverage_summary()

    def verify_citation(self, result: Dict) -> bool:
        metadata = result.get("metadata", {}) if isinstance(result, dict) else {}
        filename = metadata.get("filename") or metadata.get("source") or metadata.get("title")
        page = metadata.get("page")
        chunk_id = metadata.get("chunk_id") or result.get("doc_id")
        if not filename or not isinstance(page, int) or page < 1 or not chunk_id:
            return False
        project_root = Path(self.index_path).parent.parent
        pdf_path = next(project_root.rglob(filename), None) if filename else None
        if not pdf_path or not pdf_path.exists():
            return False
        try:
            reader = PdfReader(str(pdf_path))
            return 1 <= page <= len(reader.pages)
        except (OSError, ValueError):
            return False

    def assess_evidence(self, query: str, results: List[Dict]) -> str:
        if not results:
            return "insufficient"

        query_topics = self.diagnostics.detect_query_topic(query)
        combined = " ".join(
            str(item.get("metadata", {}).get("text", "")).lower()
            for item in results
            if isinstance(item, dict)
        )
        if not combined.strip():
            return "insufficient"

        if query_topics:
            topic_matches = 0
            for topic in query_topics:
                keywords = self.diagnostics.topic_keywords[topic]
                if any(keyword.lower() in combined for keyword in keywords["hindi"] + keywords["english"]):
                    topic_matches += 1
            if topic_matches == 0:
                return "insufficient"

        query_tokens = set(self.normalizer.normalize(query).split())
        evidence_tokens = set(self.normalizer.normalize(combined).split())
        overlap = len(query_tokens & evidence_tokens)
        if overlap >= 3:
            return "sufficient"
        return "unknown"
