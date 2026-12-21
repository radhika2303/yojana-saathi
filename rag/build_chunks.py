"""Step 2 of the RAG pipeline: split documents into chunks and write chunks.jsonl.

Usage:
    python -m rag.build_chunks              # build chunks and print statistics
    python -m rag.build_chunks --preview 3  # also print 3 random chunks to read by eye
"""
import argparse
import json
import random
import statistics
from collections import Counter, defaultdict

from rag.chunking import chunk_document
from rag.config import CHUNKS_FILE, DOCUMENTS_FILE, SCHEMES_FILE


def load_scheme_names():
    schemes = json.loads(SCHEMES_FILE.read_text(encoding="utf-8"))
    names = {s["id"]: s["name"] for s in schemes}
    names["general"] = "General"
    return names


def print_stats(chunks):
    lengths = [len(c["text"]) for c in chunks]
    sections = defaultdict(set)
    for c in chunks:
        sections[c["source"]].add(c["section"])

    print(f"Chunks: {len(chunks)}")
    print(f"Length (characters): min {min(lengths)}, median {int(statistics.median(lengths))}, "
          f"mean {int(statistics.mean(lengths))}, max {max(lengths)}")
    print(f"Short chunks (under 150 characters): {sum(1 for n in lengths if n < 150)}\n")
    print("Chunks and sections per file:")
    per_source = Counter(c["source"] for c in chunks)
    for source, count in sorted(per_source.items()):
        print(f"  {source.ljust(42)} {count:>4} chunks, {len(sections[source]):>3} sections")


def print_preview(chunks, count):
    for chunk in random.Random(42).sample(chunks, min(count, len(chunks))):
        print("\n" + "=" * 70)
        print(f"{chunk['context']} | {chunk['source']} | page {chunk['page']} | {len(chunk['text'])} chars")
        print("-" * 70)
        print(chunk["text"][:600])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", type=int, default=0, help="print N random chunks")
    args = parser.parse_args()

    if not DOCUMENTS_FILE.exists():
        raise SystemExit("documents.jsonl not found. Run first: python -m rag.ingest")

    names = load_scheme_names()
    by_source = defaultdict(list)
    for line in DOCUMENTS_FILE.read_text(encoding="utf-8").splitlines():
        doc = json.loads(line)
        by_source[doc["source"]].append(doc)

    chunks = []
    for source, pages in by_source.items():
        pages.sort(key=lambda d: d["page"])
        scheme_id = pages[0]["scheme_id"]
        chunks += chunk_document([(p["page"], p["text"]) for p in pages],
                                 scheme_id, names.get(scheme_id, scheme_id), source)

    if not chunks:
        raise SystemExit("No chunks were produced. Check data/processed/documents.jsonl")

    CHUNKS_FILE.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks),
                           encoding="utf-8")
    print_stats(chunks)
    if args.preview:
        print_preview(chunks, args.preview)


if __name__ == "__main__":
    main()