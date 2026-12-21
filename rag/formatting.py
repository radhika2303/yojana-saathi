"""Helpers to build the prompt context and to turn citations into real sources."""
import re

CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")  # matches [1] and [1, 3]


def format_context(docs):
    """Number each chunk so the model can cite it as [1], [2], ..."""
    blocks = []
    for number, doc in enumerate(docs, start=1):
        meta = doc.metadata
        header = f"[{number}] ({meta['scheme_name']}, {meta['source']}, page {meta['page']})"
        blocks.append(f"{header}\n{doc.page_content}")
    return "\n\n".join(blocks)


def cited_numbers(answer, max_number):
    """Citation numbers used in the answer, in order of first use. Invented numbers are dropped."""
    numbers = []
    for match in CITATION.finditer(answer):
        for part in match.group(1).split(","):
            number = int(part)
            if 1 <= number <= max_number and number not in numbers:
                numbers.append(number)
    return numbers


def build_sources(docs, numbers):
    """Source records come from the chunk metadata, never from text written by the model."""
    sources = []
    for number in numbers:
        doc = docs[number - 1]
        meta = doc.metadata
        sources.append({
            "number": number,
            "scheme_id": meta["scheme_id"],
            "scheme_name": meta["scheme_name"],
            "source": meta["source"],
            "page": meta["page"],
            "section": meta["section"],
            "snippet": doc.page_content[:300],
        })
    return sources