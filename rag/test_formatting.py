"""Tests for context formatting and citation handling. Run: pytest rag -v"""
from langchain_core.documents import Document

from rag.formatting import build_sources, cited_numbers, format_context


def make_doc(text, page=3):
    return Document(page_content=text, metadata={
        "scheme_id": "pm_kisan", "scheme_name": "PM-KISAN",
        "source": "pm_kisan_guidelines.pdf", "page": page, "section": "ELIGIBILITY",
    })


def test_context_blocks_are_numbered():
    context = format_context([make_doc("First"), make_doc("Second", page=4)])
    assert context.startswith("[1] (PM-KISAN, pm_kisan_guidelines.pdf, page 3)\nFirst")
    assert "[2] (PM-KISAN, pm_kisan_guidelines.pdf, page 4)\nSecond" in context


def test_citation_numbers_are_extracted_in_order_without_duplicates():
    assert cited_numbers("A [2]. B [1]. C [2].", 3) == [2, 1]


def test_combined_citations_are_understood():
    assert cited_numbers("Both passages agree [1, 3].", 3) == [1, 3]


def test_invented_citation_numbers_are_ignored():
    assert cited_numbers("See [7] and [0].", 3) == []


def test_sources_come_from_metadata_not_from_the_model():
    docs = [make_doc("First"), make_doc("Second", page=4)]
    assert build_sources(docs, [2]) == [{
        "number": 2, "scheme_id": "pm_kisan", "scheme_name": "PM-KISAN",
        "source": "pm_kisan_guidelines.pdf", "page": 4, "section": "ELIGIBILITY",
        "snippet": "Second",
    }]