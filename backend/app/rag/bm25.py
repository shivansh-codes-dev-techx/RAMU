import math
from typing import List, Dict

class BM25:
    def __init__(self, corpus: List[List[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus_size = len(corpus)
        if not corpus:
            raise ValueError("BM25 corpus must not be empty")
        self.avg_dl = sum(len(doc) for doc in corpus) / self.corpus_size
        if self.avg_dl == 0:
            raise ValueError("BM25 corpus documents must not all be empty")
        self.doc_freqs = {}
        self.idf = {}
        self._calculate_idf(corpus)

    def _calculate_idf(self, corpus):
        for doc in corpus:
            unique_terms = set(doc)
            for term in unique_terms:
                self.doc_freqs[term] = self.doc_freqs.get(term, 0) + 1

        for term, freq in self.doc_freqs.items():
            self.idf[term] = math.log((self.corpus_size - freq + 0.5) / (freq + 0.5) + 1.0)

    def score(self, query: List[str], doc: List[str]) -> float:
        score = 0.0
        doc_len = len(doc)
        doc_counts = {term: doc.count(term) for term in set(doc)}

        for term in query:
            if term in self.idf:
                freq = doc_counts.get(term, 0)
                numerator = self.idf[term] * freq * (self.k1 + 1)
                denominator = freq + self.k1 * (1 - self.b + self.b * (doc_len / self.avg_dl))
                score += numerator / denominator
        return score
