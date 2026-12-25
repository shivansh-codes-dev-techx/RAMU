import json
import os
from typing import List, Dict
from app.rag.normalizer import HindiNormalizer

class InvertedIndex:
    def __init__(self, index_path: str = None):
        if index_path is None:
            # Resolve relative to project root (up 3 levels from backend/app/rag)
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.index_path = os.path.join(project_root, "agricultural_data", "index")
        else:
            self.index_path = index_path
        self.normalizer = HindiNormalizer()
        self.index = {} # term -> {doc_id: tf}
        self.metadata = {} # doc_id -> metadata
        self.corpus = [] # for BM25

        if not os.path.exists(self.index_path):
            os.makedirs(self.index_path)

    def add_document(self, doc_id: str, text: str, metadata: Dict):
        normalized_text = self.normalizer.normalize(text)
        tokens = normalized_text.split()
        self.corpus.append(tokens)
        self.metadata[doc_id] = metadata

        for term in set(tokens):
            if term not in self.index:
                self.index[term] = {}
            self.index[term][doc_id] = tokens.count(term)

    def save(self):
        with open(os.path.join(self.index_path, "index.json"), "w", encoding="utf-8") as f:
            json.dump(self.index, f, ensure_ascii=False)
        with open(os.path.join(self.index_path, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, ensure_ascii=False)
