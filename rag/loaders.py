"""Read files into a list of page texts."""
import hashlib
from pathlib import Path

import pymupdf


def file_hash(path):
    """SHA-256 fingerprint of a file. Changes if even one byte changes."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_pdf(path):
    """Return a list of page texts (index 0 is page 1)."""
    with pymupdf.open(path) as doc:
        if doc.needs_pass:
            raise ValueError("the PDF is password protected")
        return [page.get_text("text", sort=True) for page in doc]


def load_text(path):
    """Plain text and Markdown files count as a single page."""
    return [Path(path).read_text(encoding="utf-8", errors="replace")]


def load_file(path):
    if Path(path).suffix.lower() == ".pdf":
        return load_pdf(path)
    return load_text(path)