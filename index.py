"""An inverted index with BM25 scoring. Small enough to read, small enough to run
in a browser (docs/app.js is the same scoring, in JavaScript)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict

import morph


class Index:
    def __init__(self, documents: list[str], level: int, lexicon: set[str],
                 k1: float = 1.5, b: float = 0.75, exact_weight: float = 5.0):
        # Level 4 is the ladder's last two rungs at once: the stem index decides
        # what matches, and an exact-form field decides what ranks first. That is
        # the combination a real search engine uses, and it is the answer to the
        # ranking cost the pure-stem levels pay.
        self.exact_weight = exact_weight if level == 4 else 0.0
        self.level = 3 if level == 4 else level
        self.lexicon = lexicon
        self.k1 = k1
        self.b = b
        self.documents = documents
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self.exact: dict[str, set[int]] = defaultdict(set)
        self.lengths: list[int] = []
        for doc_id, text in enumerate(documents):
            terms = morph.tokens(text, level, lexicon)
            self.lengths.append(len(terms))
            for term, count in Counter(terms).items():
                self.postings[term].append((doc_id, count))
            if self.exact_weight:
                for word in set(morph.raw_words(text)):
                    self.exact[morph.fold(word)].add(doc_id)
        self.total = len(documents)
        self.average = sum(self.lengths) / self.total if self.total else 0.0

    def idf(self, term: str) -> float:
        n = len(self.postings.get(term, ()))
        return math.log(1 + (self.total - n + 0.5) / (n + 0.5))

    def search(self, query: str, limit: int = 10) -> list[tuple[int, float]]:
        terms = morph.tokens(query, self.level, self.lexicon)
        if not terms:
            return []
        scores: dict[int, float] = defaultdict(float)
        for term in set(terms):
            idf = self.idf(term)
            for doc_id, tf in self.postings.get(term, ()):
                norm = 1 - self.b + self.b * self.lengths[doc_id] / (self.average or 1)
                scores[doc_id] += idf * tf * (self.k1 + 1) / (tf + self.k1 * norm)
        if self.exact_weight:
            for word in set(morph.raw_words(query)):
                for doc_id in self.exact.get(morph.fold(word), ()):
                    scores[doc_id] += self.exact_weight
        return sorted(scores.items(), key=lambda item: -item[1])[:limit]
