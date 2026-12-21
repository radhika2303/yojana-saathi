"""Step 1 of the RAG pipeline: read raw files, clean them, write data/processed/documents.jsonl.

Usage:  python -m rag.ingest
Safe to re-run at any time. The manifest shows what is new, changed or removed.
"""
import json
from collections import Counter
from datetime import datetime, timezone

from rag.cleaning import clean_pages
from rag.config import (DOCUMENTS_FILE, MANIFEST_FILE, MIN_PAGE_CHARS, PROCESSED_DIR,
                        RAW_DIR, SCHEMES_FILE, SUPPORTED_EXTENSIONS)
from rag.loaders import file_hash, load_file


def load_scheme_ids():
    schemes = json.loads(SCHEMES_FILE.read_text(encoding="utf-8"))
    # Longest ids first, so a short id that is the prefix of a longer one never wins
    return sorted((s["id"] for s in schemes), key=len, reverse=True)


def infer_scheme_id(path, scheme_ids):
    """data/raw/pm_kisan_guidelines.pdf or data/raw/pm_kisan/guide.pdf -> 'pm_kisan'."""
    names = [path.stem] if path.parent == RAW_DIR else [path.parent.name, path.stem]
    for name in names:
        name = name.lower().replace("-", "_").replace(" ", "_")
        for scheme_id in scheme_ids:
            if name == scheme_id or name.startswith(scheme_id + "_"):
                return scheme_id
    return None


def ingest():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    scheme_ids = load_scheme_ids()
    previous = {}
    if MANIFEST_FILE.exists():
        previous = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))

    files = sorted(p for p in RAW_DIR.rglob("*")
                   if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS)
    if not files:
        raise SystemExit(f"No files found in {RAW_DIR}. Put the scheme PDFs there first.")

    manifest, statuses, documents, problems = {}, {}, [], []

    for path in files:
        key = path.relative_to(RAW_DIR).as_posix()
        digest = file_hash(path)
        if key not in previous:
            statuses[key] = "new"
        elif previous[key]["sha256"] != digest:
            statuses[key] = "changed"
        else:
            statuses[key] = "unchanged"

        try:
            pages = clean_pages(load_file(path))
        except Exception as error:  # one broken file must not stop the whole run
            problems.append(f"{key}: could not be read ({error})")
            continue

        scheme_id = infer_scheme_id(path, scheme_ids) or "general"
        if scheme_id == "general":
            problems.append(f"{key}: no scheme id in the file or folder name, stored as 'general'")

        scanned = [n for n, text in enumerate(pages, start=1) if len(text) < MIN_PAGE_CHARS]
        if path.suffix.lower() == ".pdf" and len(scanned) > len(pages) / 2:
            problems.append(f"{key}: most pages have no text, it is probably a scan (see the OCR tip)")

        for number, text in enumerate(pages, start=1):
            if text:
                documents.append({"source": key, "scheme_id": scheme_id, "page": number, "text": text})

        manifest[key] = {
            "sha256": digest,
            "scheme_id": scheme_id,
            "pages": len(pages),
            "chars": sum(len(t) for t in pages),
            "scanned_pages": scanned,
            "processed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    removed = sorted(set(previous) - set(manifest))
    counts = Counter(statuses[key] for key in manifest)

    DOCUMENTS_FILE.write_text(
        "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in documents), encoding="utf-8")
    MANIFEST_FILE.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Files: {len(manifest)}  (new {counts['new']}, changed {counts['changed']}, "
          f"unchanged {counts['unchanged']}, removed {len(removed)})")
    print(f"Pages with text: {len(documents)}   Characters: {sum(len(d['text']) for d in documents):,}\n")
    for key, entry in manifest.items():
        print(f"  {key.ljust(42)} {entry['scheme_id'].ljust(16)} "
              f"{entry['pages']:>4} pages {entry['chars']:>9,} chars")
    if problems:
        print("\nProblems:")
        for problem in problems:
            print("  -", problem)
    print(f"\nWritten: {DOCUMENTS_FILE.relative_to(DOCUMENTS_FILE.parent.parent.parent)}")


if __name__ == "__main__":
    ingest()