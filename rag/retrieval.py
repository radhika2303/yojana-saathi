"""Retrieval: vector search, keyword search (BM25), hybrid fusion, reranking and a scheme filter.

Usage:
    python -m rag.retrieval "PMFBY claim kitne din mein milta hai"
    python -m rag.retrieval "who can apply" --scheme pm_kisan --k 3
    python -m rag.retrieval "Tarun Plus limit" --mode vector --no-rerank --no-filter
"""
import argparse
from functools import lru_cache

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from rag.config import AUTO_FILTER, CANDIDATES, RETRIEVAL_MODE, RRF_K, TOP_K, USE_RERANKER
from rag.embeddings import get_embeddings
from rag.hybrid import reciprocal_rank_fusion, tokenize
from rag.reranker import rerank as rerank_chunks
from rag.router import detect_scheme
from rag.vectorstore import get_store


def similarity_from_distance(distance):
    """Chroma returns the squared L2 distance by default. For unit-length vectors this converts
    to cosine similarity: 1.0 means the same meaning, around 0 means unrelated."""
    return 1 - distance / 2


def vector_search(question, k, scheme_id=None):
    """Meaning-based search with embeddings."""
    metadata_filter = {"scheme_id": scheme_id} if scheme_id else None
    results = get_store().similarity_search_with_score(question, k=k, filter=metadata_filter)
    documents = []
    for document, distance in results:
        document.metadata["similarity"] = round(similarity_from_distance(distance), 3)
        documents.append(document)
    return documents


@lru_cache(maxsize=1)
def _keyword_index():
    """All indexed chunks plus a BM25 index over their text. Built once per process."""
    data = get_store().get()
    documents = [Document(page_content=text, metadata=meta)
                 for text, meta in zip(data["documents"], data["metadatas"])]
    if not documents:
        return documents, None
    return documents, BM25Okapi([tokenize(d.page_content) for d in documents])


def keyword_search(question, k, scheme_id=None):
    """Exact-word search with BM25. Returns copies, so scores never leak between questions."""
    documents, bm25 = _keyword_index()
    if bm25 is None:
        return []
    scores = bm25.get_scores(tokenize(question))
    ranked = sorted(zip(documents, scores), key=lambda pair: pair[1], reverse=True)

    results = []
    for document, score in ranked:
        if score <= 0:
            break
        if scheme_id and document.metadata["scheme_id"] != scheme_id:
            continue
        results.append(Document(page_content=document.page_content, metadata=dict(document.metadata)))
        if len(results) == k:
            break
    return results


def add_similarity(question, documents):
    """Embedding similarity for chunks that do not have it yet (those found only by BM25)."""
    missing = [d for d in documents if "similarity" not in d.metadata]
    if not missing:
        return
    embeddings = get_embeddings()
    query = embeddings.embed_query(question)
    vectors = embeddings.embed_documents([d.page_content for d in missing])
    for document, vector in zip(missing, vectors):
        document.metadata["similarity"] = round(sum(a * b for a, b in zip(query, vector)), 3)


def search(question, k=TOP_K, scheme_id=None, mode=RETRIEVAL_MODE, rerank=USE_RERANKER,
           auto_filter=AUTO_FILTER):
    """The k most relevant chunks as LangChain Documents.

    mode:        "vector", "bm25" or "hybrid" (vector + bm25 combined with rank fusion)
    rerank:      re-sort the candidates with a cross-encoder
    auto_filter: if the question names one scheme, search only that scheme's chunks
    """
    if scheme_id is None and auto_filter:
        scheme_id = detect_scheme(question)
    pool = CANDIDATES if rerank else k  # candidates to fetch before reranking

    if mode == "vector":
        documents = vector_search(question, pool, scheme_id)
    elif mode == "bm25":
        documents = keyword_search(question, pool, scheme_id)
    elif mode == "hybrid":
        vector_docs = vector_search(question, pool, scheme_id)
        keyword_docs = keyword_search(question, pool, scheme_id)
        by_id = {d.metadata["chunk_id"]: d for d in keyword_docs}
        by_id.update({d.metadata["chunk_id"]: d for d in vector_docs})  # these already have similarity
        order = reciprocal_rank_fusion(
            [[d.metadata["chunk_id"] for d in vector_docs], [d.metadata["chunk_id"] for d in keyword_docs]],
            k=RRF_K,
        )
        documents = [by_id[chunk_id] for chunk_id in order[:pool]]
    else:
        raise ValueError(f"Unknown mode '{mode}'. Use vector, bm25 or hybrid.")

    add_similarity(question, documents)
    if rerank:
        documents = rerank_chunks(question, documents)
    return documents[:k]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--k", type=int, default=TOP_K)
    parser.add_argument("--scheme", default=None, help="only search chunks of this scheme id")
    parser.add_argument("--mode", default=RETRIEVAL_MODE, choices=["vector", "bm25", "hybrid"])
    parser.add_argument("--no-rerank", action="store_true")
    parser.add_argument("--no-filter", action="store_true")
    args = parser.parse_args()

    documents = search(args.question, args.k, args.scheme, mode=args.mode,
                       rerank=USE_RERANKER and not args.no_rerank,
                       auto_filter=AUTO_FILTER and not args.no_filter)
    for rank, doc in enumerate(documents, start=1):
        meta = doc.metadata
        extra = f"  rerank {meta['rerank_score']}" if "rerank_score" in meta else ""
        print(f"\n#{rank}  similarity {meta['similarity']}{extra}  {meta['scheme_name']}")
        print(f"    {meta['source']}, page {meta['page']}, section: {meta['section']}")
        print("    " + doc.page_content.replace("\n", " ")[:300])


if __name__ == "__main__":
    main()