"""
Corpus Coverage Diagnostics for RAG System.

Analyzes indexed corpus to identify which crop/topic combinations have evidence.
Enables RAG service to detect when sufficient evidence is unavailable.
"""

from typing import Dict, List, Set, Tuple
from collections import defaultdict

class CorpusCoverageDiagnostics:
    """
    Analyzes corpus coverage for agricultural topics and crops.

    Tracks:
    - Which crops have indexed content
    - Which topics have indexed content per crop
    - Document counts per crop-topic combination
    """

    def __init__(self, metadata: Dict, corpus_doc_ids: List[str]):
        """
        Initialize diagnostics with corpus metadata.

        Args:
            metadata: Document metadata dict {doc_id: {text, title, page, ...}}
            corpus_doc_ids: List of valid document IDs in corpus
        """
        self.metadata = metadata
        self.corpus_doc_ids = corpus_doc_ids

        # Topic keywords for content analysis
        self.topic_keywords = {
            "irrigation": {
                "hindi": ["सिंचाई"],
                "english": ["irrigation", "irrigate", "watering"],
            },
            "varieties": {
                "hindi": ["किस्म", "किस्में", "प्रजाति"],
                "english": ["variety", "varieties", "cultivar"],
            },
            "diseases": {
                "hindi": ["बीमारी", "रोग", "रतुआ"],
                "english": ["disease", "rust", "blight", "rot"],
            },
            "pests": {
                "hindi": ["कीट"],
                "english": ["pest", "insect", "aphid"],
            },
            "sowing": {
                "hindi": ["बुवाई", "बुआई"],
                "english": ["sowing", "seeding", "planting"],
            },
            "fertilizer": {
                "hindi": ["खाद", "उर्वरक", "पोषक"],
                "english": ["fertilizer", "nutrient", "nitrogen", "phosphorus"],
            },
            "yellowing": {
                "hindi": ["पीले", "पीली", "पीला"],
                "english": ["yellow", "yellowing", "chlorosis"],
            },
        }

        # Crop keywords
        self.crop_keywords = {
            "wheat": {"wheat", "गेहूं", "गेहूँ", "गेहू"},
            "rice": {"rice", "paddy", "धान", "चावल"},
        }

        # Build coverage index
        self.coverage = self._analyze_coverage()

    def _analyze_coverage(self) -> Dict:
        """
        Analyze corpus to build coverage index.

        Returns:
            Dict with structure:
            {
                "wheat": {
                    "irrigation": {"doc_count": N, "doc_ids": [...]},
                    "varieties": {...},
                },
                "rice": {...},
                "generic": {...}  # Documents with no specific crop
            }
        """
        coverage = {
            "wheat": defaultdict(lambda: {"doc_count": 0, "doc_ids": []}),
            "rice": defaultdict(lambda: {"doc_count": 0, "doc_ids": []}),
            "generic": defaultdict(lambda: {"doc_count": 0, "doc_ids": []}),
        }

        for doc_id in self.corpus_doc_ids:
            if doc_id not in self.metadata:
                continue

            meta = self.metadata[doc_id]
            text = meta.get("text", "").lower()

            # Determine document crop
            has_wheat = any(kw in text for kw in self.crop_keywords["wheat"])
            has_rice = any(kw in text for kw in self.crop_keywords["rice"])

            if has_wheat and not has_rice:
                doc_crop = "wheat"
            elif has_rice and not has_wheat:
                doc_crop = "rice"
            elif has_wheat and has_rice:
                # Mixed crop - count for both
                doc_crops = ["wheat", "rice"]
            else:
                doc_crops = ["generic"]

            if not (has_wheat and has_rice):
                doc_crops = [doc_crop if has_wheat or has_rice else "generic"]

            # Check which topics are covered
            for topic, keywords in self.topic_keywords.items():
                topic_present = any(
                    kw in text
                    for kw in keywords["hindi"] + keywords["english"]
                )

                if topic_present:
                    for crop in doc_crops:
                        coverage[crop][topic]["doc_count"] += 1
                        coverage[crop][topic]["doc_ids"].append(doc_id)

        return dict(coverage)

    def get_coverage_summary(self) -> Dict:
        """
        Get summary of corpus coverage.

        Returns:
            Dict with crop-topic coverage counts
        """
        summary = {}
        for crop, topics in self.coverage.items():
            summary[crop] = {
                topic: data["doc_count"]
                for topic, data in topics.items()
            }
        return summary

    def has_sufficient_evidence(
        self,
        crop: str,
        topic: str,
        min_docs: int = 3
    ) -> Tuple[str, int]:
        """
        Check if corpus has sufficient evidence for a crop-topic query.

        IMPORTANT: This method counts documents containing KEYWORDS, not verified answers.
        A document may mention "wheat" and "irrigation" without providing irrigation timing.

        Args:
            crop: Crop name ("wheat", "rice", or "generic")
            topic: Topic name (must be in topic_keywords)
            min_docs: Minimum document count for keyword presence

        Returns:
            Tuple of (evidence_status, actual_count) where evidence_status is:
            - "UNKNOWN": Cannot verify if documents answer the question (keyword presence only)
            - "INSUFFICIENT": Fewer than min_docs with matching keywords
            - "NONE": No documents found
        """
        if crop not in self.coverage:
            return "NONE", 0

        if topic not in self.coverage[crop]:
            return "NONE", 0

        count = self.coverage[crop][topic]["doc_count"]

        if count >= min_docs:
            # We have documents with keywords, but cannot verify they answer questions
            return "UNKNOWN", count
        elif count > 0:
            return "INSUFFICIENT", count
        else:
            return "NONE", count

    def detect_query_topic(self, query: str) -> List[str]:
        """
        Detect which topics are mentioned in a query.

        Args:
            query: Query string

        Returns:
            List of detected topic names
        """
        query_lower = query.lower()
        detected = []

        for topic, keywords in self.topic_keywords.items():
            if any(kw in query_lower for kw in keywords["hindi"] + keywords["english"]):
                detected.append(topic)

        return detected

    def detect_query_crop(self, query: str) -> str:
        """
        Detect primary crop mentioned in query.

        Args:
            query: Query string

        Returns:
            Crop name ("wheat", "rice", or empty string)
        """
        query_lower = query.lower()

        wheat_match = any(kw in query_lower for kw in self.crop_keywords["wheat"])
        rice_match = any(kw in query_lower for kw in self.crop_keywords["rice"])

        if wheat_match and not rice_match:
            return "wheat"
        elif rice_match and not wheat_match:
            return "rice"
        else:
            return ""

    def diagnose_query_coverage(self, query: str) -> Dict:
        """
        Diagnose coverage for a specific query.

        IMPORTANT: This diagnosis reports KEYWORD PRESENCE, not verified answer quality.
        Documents may contain relevant keywords without answering the specific question.

        Args:
            query: Query string

        Returns:
            Dict with diagnosis:
            {
                "crop": str,
                "topics": List[str],
                "keyword_coverage_status": str,  # "UNKNOWN", "INSUFFICIENT", "NONE"
                "topic_document_counts": Dict[str, int],  # Keyword match counts
                "evidence_status_per_topic": Dict[str, str],  # Status per topic
                "recommendation": str,
                "warning": str  # Clarifies keyword presence ≠ verified answers
            }
        """
        crop = self.detect_query_crop(query)
        topics = self.detect_query_topic(query)

        if not crop:
            crop = "generic"

        topic_document_counts = {}
        evidence_status_per_topic = {}

        overall_status = "UNKNOWN"  # Start optimistic, downgrade if needed

        for topic in topics:
            status, count = self.has_sufficient_evidence(crop, topic)
            topic_document_counts[topic] = count
            evidence_status_per_topic[topic] = status

            # Downgrade overall status
            if status == "NONE":
                overall_status = "NONE"
            elif status == "INSUFFICIENT" and overall_status != "NONE":
                overall_status = "INSUFFICIENT"

        # Generate recommendation
        if not topics:
            recommendation = "Query does not match known agricultural topics"
            overall_status = "NONE"
        elif overall_status == "UNKNOWN":
            recommendation = f"Found documents with matching keywords ({crop} + {', '.join(topics)}), but cannot verify if they answer the specific question"
        elif overall_status == "INSUFFICIENT":
            insufficient_topics = [t for t, s in evidence_status_per_topic.items() if s == "INSUFFICIENT"]
            recommendation = f"Insufficient keyword matches for: {', '.join(insufficient_topics)}"
        else:
            recommendation = f"No documents found with {crop} + {', '.join(topics)} keywords"

        return {
            "crop": crop,
            "topics": topics,
            "keyword_coverage_status": overall_status,
            "topic_document_counts": topic_document_counts,
            "evidence_status_per_topic": evidence_status_per_topic,
            "recommendation": recommendation,
            "warning": "Keyword presence does not guarantee answer quality. Documents may mention topics without providing requested information.",
        }
