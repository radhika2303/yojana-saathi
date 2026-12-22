"""Helpers for keyword search and for combining ranked lists."""
import re

TOKEN = re.compile(r"[\w\u0900-\u097F]+")


def tokenize(text):
    """Lowercase words. The Devanagari range keeps Hindi words with vowel signs in one piece."""
    return TOKEN.findall(text.lower())


def reciprocal_rank_fusion(rankings, k=60):
    """Combine several ranked lists of ids into one.

    Every list gives an id the score 1 / (k + rank). An id that is near the top of any list gets a
    high total. Only ranks matter, so scores from different systems never need to be compared.
    """
    scores = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)