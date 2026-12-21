"""Tests for the indexing logic. Run: pytest rag -v"""
from rag.index import plan_changes, to_document


def test_plan_changes_adds_new_and_removes_stale():
    to_add, to_remove = plan_changes(["a", "b", "c"], ["b", "c", "d"])
    assert to_add == ["d"]
    assert to_remove == ["a"]


def test_nothing_to_do_when_the_index_is_up_to_date():
    assert plan_changes(["a", "b"], ["a", "b"]) == ([], [])


def test_stored_text_starts_with_the_context_header():
    chunk = {
        "chunk_id": "x", "scheme_id": "pmfby", "scheme_name": "PM Fasal Bima Yojana",
        "source": "pmfby_faq.pdf", "page": 2, "section": "PREMIUM",
        "context": "Scheme: PM Fasal Bima Yojana | Section: PREMIUM",
        "text": "Farmers pay 2% for kharif crops.",
    }
    document = to_document(chunk)
    assert document.page_content.startswith("Scheme: PM Fasal Bima Yojana")
    assert document.metadata["page"] == 2