"""
Agricultural Terminology Dictionary for Hindi-English Query Expansion.

Maps Hindi agricultural terms and phrases to their English equivalents.
Designed for deterministic query expansion to enable cross-lingual retrieval.
"""

from typing import List, Set, Dict
import re

class AgriculturalDictionary:
    """
    Maintains a curated dictionary of Hindi-English agricultural terminology.

    Prioritizes phrase-level mappings over individual words to maintain
    semantic accuracy and prevent uncontrolled expansion.
    """

    def __init__(self):
        # Phrase-level mappings (checked first, highest priority)
        self.phrase_mappings = {
            # Irrigation timing phrases
            "पहली सिंचाई": ["first irrigation"],
            "देर से बुवाई": ["late sowing"],
            "समय पर बुवाई": ["timely sowing"],
            "पीले पत्ते": ["yellow leaves", "chlorosis"],
            "पीला रतुआ": ["yellow rust"],
            "भूरा रतुआ": ["brown rust"],
            "काला रतुआ": ["black rust"],
            "पोषक तत्व": ["nutrients", "nutrient"],

            # Crop management phrases
            "खरपतवार नियंत्रण": ["weed control"],
            "कीट नियंत्रण": ["pest control"],
            "रोग प्रबंधन": ["disease management"],

            # English phrases (preserve as-is)
            "first irrigation": ["first irrigation"],
            "yellow rust": ["yellow rust"],
            "late sowing": ["late sowing"],
        }

        # Single-term mappings (word level)
        self.term_mappings = {
            # Crops
            "गेहूँ": ["wheat"],
            "गेहूं": ["wheat"],
            "गेहू": ["wheat"],
            "धान": ["rice", "paddy"],
            "चावल": ["rice", "paddy"],

            # Agricultural operations
            "सिंचाई": ["irrigation"],
            "बुवाई": ["sowing"],
            "बुआई": ["sowing"],
            "कटाई": ["harvesting"],
            "रोपाई": ["transplanting"],

            # Varieties and characteristics
            "किस्म": ["variety"],
            "किस्में": ["varieties", "variety"],
            "प्रजाति": ["variety"],

            # Plant health
            "बीमारी": ["disease"],
            "रोग": ["disease"],
            "कीट": ["pest"],
            "पत्ते": ["leaves"],
            "पत्ती": ["leaf", "leaves"],
            "पीले": ["yellow"],
            "पीला": ["yellow"],

            # Soil and nutrients
            "खाद": ["fertilizer"],
            "उर्वरक": ["fertilizer"],
            "पोषक": ["nutrient"],
            "मिट्टी": ["soil"],
            "मृदा": ["soil"],
            "सेहत": ["health"],
            "स्वास्थ्य": ["health"],
            "सुधारें": ["improve"],
            "सुधार": ["improve"],
            "जैविक": ["organic"],
            "पराली": ["stubble", "residue"],
            "अवशेष": ["residue"],
            "कम्पोस्ट": ["compost"],

            # Yield and production
            "उपज": ["yield"],
            "उत्पादन": ["production"],

            # Timing
            "पहली": ["first"],
            "पहले": ["first"],
            "देर": ["late"],
            "समय": ["time", "timing"],

            # Regions (preserve for filtering)
            "पश्चिमी": ["western"],
            "पूर्वी": ["eastern"],

            # English terms (pass through)
            "wheat": ["wheat"],
            "rice": ["rice"],
            "paddy": ["paddy"],
            "irrigation": ["irrigation"],
            "sowing": ["sowing"],
            "variety": ["variety"],
            "varieties": ["varieties"],
            "disease": ["disease"],
            "fertilizer": ["fertilizer"],
            "nutrient": ["nutrient"],
            "nutrients": ["nutrients"],
            "pest": ["pest"],
            "yield": ["yield"],
        }

        # Crop keywords for validation (case-insensitive)
        self.crop_keywords = {
            "wheat": {"wheat", "गेहूं", "गेहूँ", "गेहू"},
            "rice": {"rice", "paddy", "धान", "चावल"},
        }

    def expand_query(self, query: str) -> str:
        """
        Expand a Hindi/mixed query with English agricultural terms.

        Strategy:
        1. Check for multi-word phrases first (longest match)
        2. Add English equivalents for recognized terms
        3. Preserve all original query terms
        4. Avoid duplicate expansions

        Args:
            query: Original query string (Hindi, English, or mixed)

        Returns:
            Expanded query string with both original and English terms
        """
        query_lower = query.lower()
        expanded_terms: Set[str] = set()

        # Add all original terms
        original_tokens = query.split()
        expanded_terms.update(original_tokens)

        # Phase 1: Phrase-level expansion (check longer phrases first)
        # Sort by length descending to match longest phrases first
        sorted_phrases = sorted(self.phrase_mappings.keys(), key=len, reverse=True)
        matched_positions: Set[int] = set()
        phrase_matched_tokens: Set[str] = set()

        for phrase in sorted_phrases:
            # Find all occurrences of this phrase
            phrase_lower = phrase.lower()
            start = 0
            while True:
                pos = query_lower.find(phrase_lower, start)
                if pos == -1:
                    break

                # Check if this position overlaps with already matched phrases
                phrase_len = len(phrase)
                phrase_range = set(range(pos, pos + phrase_len))
                if not phrase_range.intersection(matched_positions):
                    # Mark these positions as matched
                    matched_positions.update(phrase_range)
                    # Track which tokens are part of phrase matches
                    phrase_matched_tokens.update(phrase.lower().split())
                    # Add English equivalents
                    expanded_terms.update(self.phrase_mappings[phrase])

                start = pos + 1

        # Phase 2: Single-term expansion (skip tokens already covered by phrases)
        for token in original_tokens:
            token_lower = token.lower().strip("?।,.!")
            # Skip if this token was part of a phrase match
            if token_lower in phrase_matched_tokens:
                continue
            if token_lower in self.term_mappings:
                # Add English equivalents
                expanded_terms.update(self.term_mappings[token_lower])

        # Return space-separated expanded query
        return " ".join(sorted(expanded_terms))

    def detect_crop(self, query: str) -> str:
        """
        Detect the primary crop mentioned in the query.

        Args:
            query: Query string

        Returns:
            Crop name ("wheat", "rice", or empty string if ambiguous/none)
        """
        query_lower = query.lower()

        def matched(kw):
            if kw.isascii():
                return re.search(rf"(?<![a-z]){re.escape(kw)}(?![a-z])", query_lower) is not None
            return kw in query_lower
        wheat_match = any(matched(kw) for kw in self.crop_keywords["wheat"])
        rice_match = any(matched(kw) for kw in self.crop_keywords["rice"])

        # Return crop only if unambiguous
        if wheat_match and not rice_match:
            return "wheat"
        elif rice_match and not wheat_match:
            return "rice"
        else:
            # Ambiguous or no crop mentioned
            return ""

    def validate_crop_relevance(self, query: str, doc_text: str, doc_title: str = "") -> bool:
        """
        Validate that a document is relevant to the query's crop context.

        Prevents rice documents from matching wheat queries and vice versa,
        unless the document genuinely covers both crops.

        Args:
            query: Original query
            doc_text: Document text
            doc_title: Document title (for stronger validation)

        Returns:
            True if document is relevant to query's crop context
        """
        query_crop = self.detect_crop(query)

        # If query has no specific crop, allow any document
        if not query_crop:
            return True

        doc_text_lower = doc_text.lower()
        doc_title_lower = doc_title.lower()

        # Count mentions of query crop in document
        query_crop_mentions = sum(
            doc_text_lower.count(kw)
            for kw in self.crop_keywords[query_crop]
        )

        # Count mentions of other crops
        other_crops = [c for c in self.crop_keywords.keys() if c != query_crop]
        other_crop_mentions = sum(
            sum(doc_text_lower.count(kw) for kw in self.crop_keywords[other_crop])
            for other_crop in other_crops
        )

        # Check title for strong crop signal
        title_has_query_crop = any(
            kw in doc_title_lower
            for kw in self.crop_keywords[query_crop]
        )

        title_has_other_crop = any(
            any(kw in doc_title_lower for kw in self.crop_keywords[other_crop])
            for other_crop in other_crops
        )

        # Strong rejection: title explicitly mentions OTHER crop, not query crop
        if title_has_other_crop and not title_has_query_crop:
            # Title is about a different crop
            # Only allow if document has substantial query crop content (e.g. comparing crops)
            if query_crop_mentions < 10:
                return False

        # Allow if document mentions query crop
        if query_crop_mentions > 0:
            # For mixed documents, require significant presence
            if other_crop_mentions > 0:
                # Require at least 30% representation
                if query_crop_mentions / (query_crop_mentions + other_crop_mentions) >= 0.3:
                    return True
                else:
                    return False
            return True

        # Reject if document heavily mentions other crops but not query crop
        if other_crop_mentions >= 5 and query_crop_mentions == 0:
            return False

        # Allow generic documents (mention neither crop specifically)
        return True
