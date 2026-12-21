"""Vector search over the indexed chunks. Day 6 will upgrade this to hybrid search + reranking.

Usage:
    python -m rag.retrieval "PMFBY claim kitne din mein milta hai"
    python -m rag.retrieval "who can apply" --scheme pm_kisan --k 3
"""
import argparse

from rag.config import TOP_K
from rag.vectorstore import get_store


def similarity_from_distance(distance):
    """Chroma returns the squared L2 distance by default. For unit-length vectors this converts
    to cosine similarity: 1.0 means the same meaning, around 0 means unrelated."""
    return 1 - distance / 2


def search(question, k=TOP_K, scheme_id=None):
    """Return the k most similar chunks as LangChain Documents (with similarity in the metadata)."""
    metadata_filter = {"scheme_id": scheme_id} if scheme_id else None
    results = get_store().similarity_search_with_score(question, k=k, filter=metadata_filter)
    documents = []
    for document, distance in results:
        document.metadata["similarity"] = round(similarity_from_distance(distance), 3)
        documents.append(document)
    return documents


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--k", type=int, default=TOP_K)
    parser.add_argument("--scheme", default=None, help="only search chunks of this scheme id")
    args = parser.parse_args()

    for rank, doc in enumerate(search(args.question, args.k, args.scheme), start=1):
        meta = doc.metadata
        print(f"\n#{rank}  similarity {meta['similarity']}  {meta['scheme_name']}")
        print(f"    {meta['source']}, page {meta['page']}, section: {meta['section']}")
        print("    " + doc.page_content.replace("\n", " ")[:300])


if __name__ == "__main__":
    main()