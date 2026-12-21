"""Clean raw text extracted from PDFs.

Removes repeated headers, footers and page numbers, and fixes broken words and lines.
Garbage in, garbage out: dirty text leads to bad retrieval.
"""
import re
import unicodedata
from collections import Counter

PAGE_NUMBER = re.compile(r"^\s*(page\s*)?\d{1,4}(\s*(of|/)\s*\d{1,4})?\s*$", re.IGNORECASE)
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SENTENCE_END = ".:;?!)\u0964"  # \u0964 is the Hindi full stop (danda)


def normalize_text(text):
    text = unicodedata.normalize("NFKC", text)  # also turns ligatures like "fi" into "fi"
    text = CONTROL_CHARS.sub("", text)
    text = text.replace("\u00ad", "")  # soft hyphen
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _signature(line):
    """Lowercase the line and replace digits, so 'Page 3' and 'Page 4' look the same."""
    return re.sub(r"\d+", "#", line.strip().lower())


def find_boilerplate(pages, min_pages=4, share=0.4):
    """Lines that repeat on many pages are headers, footers or watermarks."""
    if len(pages) < min_pages:
        return set()
    counts = Counter()
    for page in pages:
        signatures = {_signature(line) for line in page.split("\n") if 3 <= len(line.strip()) <= 120}
        counts.update(signatures)
    limit = max(2, int(len(pages) * share))
    return {sig for sig, count in counts.items() if count >= limit}


def _continues(previous, current):
    """The current line continues the previous one if that did not end a sentence
    and this one starts with a lowercase letter."""
    return previous[-1] not in SENTENCE_END and current[0].islower()


def join_soft_wraps(text):
    """Join lines that were only broken by the PDF layout, not by the author."""
    lines = []
    for line in text.split("\n"):
        stripped = line.strip()
        if lines and lines[-1] and stripped and _continues(lines[-1], stripped):
            lines[-1] = lines[-1] + " " + stripped
        else:
            lines.append(stripped)
    return "\n".join(lines)


def clean_pages(pages):
    """Clean a list of raw page texts. Returns a list of clean page texts."""
    pages = [normalize_text(page) for page in pages]
    boilerplate = find_boilerplate(pages)

    cleaned = []
    for page in pages:
        lines = [line for line in page.split("\n")
                 if not PAGE_NUMBER.match(line) and _signature(line) not in boilerplate]
        text = "\n".join(lines)
        text = re.sub(r"(\w)-\n([a-z])", r"\1\2", text)  # "bene-\nfit" -> "benefit"
        text = re.sub(r"[ \t]+", " ", text)
        text = join_soft_wraps(text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        cleaned.append(text)
    return cleaned