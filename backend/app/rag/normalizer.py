import unicodedata
import re

from typing import List

class HindiNormalizer:
    def __init__(self):
        self.spelling_map = {
            "गेहूँ": "गेहूं",
            "गेहू": "गेहूं",
            "धान/चावल": "धान",
            "चावल": "धान",
            "कीटनाशक": "कीट",
            "सिंचाई": "सिंचाई"
        }
        # Simplified Hindi stop-words
        self.stop_words = {"है", "और", "में", "का", "की", "के", "को", "से", "ही", "भी"}

    def normalize(self, text: str) -> str:
        text = unicodedata.normalize('NFC', text)
        text = text.lower()

        text = text.replace("गेहूँ", "गेहूं")
        text = re.sub(r"गेहू(?![ूं])", "गेहूं", text)
        text = text.replace("धान/चावल", "धान")
        text = text.replace("चावल", "धान")
        text = text.replace("कीटनाशक", "कीट")
        text = unicodedata.normalize("NFC", text)

        text = re.sub(r'[^\w\s\u0900-\u097F]', '', text)

        tokens = text.split()
        tokens = [t for t in tokens if t not in self.stop_words]
        return unicodedata.normalize("NFC", " ".join(tokens))

    def get_synonyms(self, term: str) -> List[str]:
        # Simple expansion logic
        synonyms = [term]
        if term == "धान":
            synonyms.append("चावल")
        elif term == "गेहूं":
            synonyms.append("गेहूँ")
        return synonyms
