"""Step 3 of the RAG pipeline: embed the chunks and store them in ChromaDB.

Usage:
    python -m rag.index             # add new chunks and remove stale ones
    python -m rag.index --rebuild   # delete the collection and index everything again
"""
import argparse
import json
import time

from langchain_core.documents import Document

from rag.config import CHUNKS_FILE
from rag.vectorstore import get_store

BATCH_SIZE = 64
METADATA_FIELDS = ("chunk_id", "scheme_id", "scheme_name", "source", "page", "section")


def load_chunks():
    lines = CHUNKS_FILE.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def to_document(chunk):
    """The stored text includes the context header, so it is part of the embedding too."""
    return Document(
        page_content=f"{chunk['context']}\n{chunk['text']}",
        metadata={field: chunk[field] for field in METADATA_FIELDS},
    )


def plan_changes(existing_ids, chunk_ids):
    """Which chunk ids must be added, and which stored ids are stale and must be removed?"""
    existing = set(existing_ids)
    to_add = [i for i in chunk_ids if i not in existing]
    to_remove = sorted(existing - set(chunk_ids))
    return to_add, to_remove


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true", help="delete everything and index again")
    args = parser.parse_args()

    if not CHUNKS_FILE.exists():
        raise SystemExit("chunks.jsonl not found. Run first: python -m rag.build_chunks")

    by_id = {chunk["chunk_id"]: chunk for chunk in load_chunks()}
    store = get_store()
    if args.rebuild:
        store.delete_collection()
        store = get_store()

    to_add, to_remove = plan_changes(store.get()["ids"], list(by_id))
    if to_remove:
        store.delete(ids=to_remove)

    started = time.time()
    for start in range(0, len(to_add), BATCH_SIZE):
        batch_ids = to_add[start:start + BATCH_SIZE]
        store.add_documents([to_document(by_id[i]) for i in batch_ids], ids=batch_ids)
        print(f"  embedded {min(start + BATCH_SIZE, len(to_add))}/{len(to_add)}")

    total = len(store.get()["ids"])
    print(f"\nAdded {len(to_add)}, removed {len(to_remove)}, total in index: {total} "
          f"({time.time() - started:.0f}s)")


if __name__ == "__main__":
    main()