"""Split documents into chunks: first by section, then by size."""
import bisect
import hashlib
import re

from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.config import CHUNK_OVERLAP, CHUNK_SIZE, MIN_SECTION_CHARS

NUMBERED_HEADING = re.compile(r"^\d+(\.\d+)*[.)]?\s+[A-Z].{2,80}$")          # "2.1 Eligibility"
STRUCTURAL_HEADING = re.compile(r"^(chapter|section|annexure|appendix|part)\b.{0,80}$", re.IGNORECASE)
ALL_CAPS_HEADING = re.compile(r"^[A-Z][A-Z0-9 ,&/()\-]{3,80}$")              # "ELIGIBILITY"
KEYWORD_HEADINGS = {
    "introduction", "objectives", "scope", "eligibility", "benefits", "exclusions",
    "documents required", "how to apply", "procedure", "definitions",
    "frequently asked questions", "faqs",
}


def is_heading(line):
    line = line.strip()
    if not line or len(line) > 90:
        return False
    if line.lower().rstrip(":") in KEYWORD_HEADINGS:
        return True
    if len(line.split()) > 12 or line.endswith((".", ",", ";")):
        return False  # headings are short and do not end like a sentence
    return bool(NUMBERED_HEADING.match(line) or STRUCTURAL_HEADING.match(line)
                or ALL_CAPS_HEADING.match(line))


def _new_section(heading, synthetic=False):
    # offsets: list of (character position in the section text, page number)
    # synthetic=True means the heading was not written in the document, we made it up
    return {"heading": heading, "text": "", "offsets": [], "synthetic": synthetic}


def split_sections(pages):
    """pages: list of (page_number, text). Returns a list of sections."""
    sections = []
    current = _new_section("Introduction", synthetic=True)
    for number, text in pages:
        for line in text.split("\n"):
            if is_heading(line):
                if current["text"].strip():
                    sections.append(current)
                current = _new_section(line.strip())
                continue
            if not current["offsets"] or current["offsets"][-1][1] != number:
                current["offsets"].append((len(current["text"]), number))
            current["text"] += line + "\n"
    if current["text"].strip():
        sections.append(current)
    return sections


def merge_small_sections(sections):
    """Merge sections that are too short into the next one, so no text is lost."""
    merged, carry = [], None
    for section in sections:
        if carry:
            # Do not copy a heading into the text if the document never had it
            head = "" if carry.get("synthetic") else carry["heading"] + "\n"
            section = {
                "heading": section["heading"],
                "text": head + carry["text"] + section["text"],
                "offsets": [(o + len(head), p) for o, p in carry["offsets"]]
                + [(o + len(head) + len(carry["text"]), p) for o, p in section["offsets"]],
            }
            carry = None
        if len(section["text"].strip()) < MIN_SECTION_CHARS:
            carry = section
        else:
            merged.append(section)
    if carry:  # a short section at the very end of the document
        merged.append(carry)
    return merged


def page_at(offsets, position):
    """Which page does this character position of the section text belong to?"""
    starts = [start for start, _ in offsets]
    index = bisect.bisect_right(starts, position) - 1
    return offsets[max(index, 0)][1]


def chunk_document(pages, scheme_id, scheme_name, source):
    """pages: list of (page_number, text). Returns a list of chunk dictionaries."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", "\u0964 ", ". ", " ", ""],  # \u0964 is the Hindi full stop
        add_start_index=True,
    )
    chunks = []
    for index, section in enumerate(merge_small_sections(split_sections(pages))):
        for piece in splitter.create_documents([section["text"]]):
            body = piece.page_content.strip()
            if not body:
                continue
            start = piece.metadata.get("start_index", 0)
            chunk_id = hashlib.sha1(f"{source}|{index}|{start}|{body[:60]}".encode("utf-8")).hexdigest()[:12]
            chunks.append({
                "chunk_id": chunk_id,
                "scheme_id": scheme_id,
                "scheme_name": scheme_name,
                "source": source,
                "page": page_at(section["offsets"], start),
                "section": section["heading"],
                "context": f"Scheme: {scheme_name} | Section: {section['heading']}",
                "text": body,
            })
    return chunks