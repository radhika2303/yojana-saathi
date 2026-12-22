"""Reranker: reads the question and a chunk together and scores how well they match."""
from functools import lru_cache

from rag.config import RERANKER_MODEL


@lru_cache(maxsize=1)
def get_reranker():
    from sentence_transformers import CrossEncoder  # imported here because it is slow

    return CrossEncoder(RERANKER_MODEL)


def rerank(question, docs):
    """Sort the chunks by relevance to the question. Adds rerank_score (0 to 1) to the metadata."""
    if not docs:
        return []
    scores = get_reranker().predict([(question, doc.page_content) for doc in docs])
    ranked = sorted(zip(docs, scores), key=lambda pair: pair[1], reverse=True)
    for doc, score in ranked:
        doc.metadata["rerank_score"] = round(float(score), 3)
    return [doc for doc, _ in ranked]