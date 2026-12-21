"""Tests for text cleaning. Run: pytest rag -v"""
from rag.cleaning import clean_pages, find_boilerplate, join_soft_wraps, normalize_text


def test_hyphenated_word_is_rejoined():
    assert clean_pages(["The bene-\nfit is paid yearly."])[0] == "The benefit is paid yearly."


def test_soft_wrapped_lines_are_joined():
    assert join_soft_wraps("The farmer must own\nland in his name.") == "The farmer must own land in his name."


def test_list_items_stay_on_separate_lines():
    text = join_soft_wraps("Documents required:\n1. Aadhaar\n2. Land records")
    assert text.split("\n") == ["Documents required:", "1. Aadhaar", "2. Land records"]


def test_repeated_header_and_page_numbers_are_removed():
    words = ["farmers", "workers", "students", "vendors", "artisans"]
    pages = [f"Ministry of Agriculture\nPage {i + 1}\nDetails for {w} are given here." for i, w in enumerate(words)]
    cleaned = clean_pages(pages)
    assert all("Ministry of Agriculture" not in page for page in cleaned)
    assert all("Page" not in page for page in cleaned)
    assert "Details for students are given here." in cleaned[2]


def test_short_documents_keep_all_lines():
    # Too few pages to tell what is a header, so nothing is removed
    assert find_boilerplate(["Same line", "Same line"]) == set()


def test_control_characters_are_removed():
    assert normalize_text("Aadhaar\x00 card\x0c") == "Aadhaar card"