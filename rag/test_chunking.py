"""Tests for section detection and chunking. Run: pytest rag -v"""
from rag.chunking import chunk_document, is_heading, merge_small_sections, split_sections
from rag.config import CHUNK_SIZE


def test_heading_detection():
    assert is_heading("2.1 Eligibility criteria")
    assert is_heading("ELIGIBILITY")
    assert is_heading("Documents required:")
    assert not is_heading("The scheme shall be implemented by the state governments.")
    assert not is_heading("")


def test_sections_are_split_at_headings():
    pages = [
        (1, "INTRODUCTION\nThis scheme helps farmers.\n\nELIGIBILITY\nAll farmer families are eligible.\n"),
        (2, "Land must be in the family name.\nBENEFITS\nRs 6000 per year."),
    ]
    sections = split_sections(pages)
    assert [s["heading"] for s in sections] == ["INTRODUCTION", "ELIGIBILITY", "BENEFITS"]
    assert "Land must be in the family name." in sections[1]["text"]


def test_tiny_sections_are_merged_into_the_next_one():
    pages = [(1, "ELIGIBILITY\nAll farmers.\nBENEFITS\n" + "Rs 6000 per year paid in three instalments. " * 10)]
    sections = merge_small_sections(split_sections(pages))
    assert len(sections) == 1
    assert sections[0]["heading"] == "BENEFITS"
    assert "All farmers." in sections[0]["text"]


def test_chunks_respect_the_size_limit():
    pages = [(1, "ELIGIBILITY\n" + "alpha " * 100), (2, "beta " * 300)]
    chunks = chunk_document(pages, "pm_kisan", "PM-KISAN", "pm_kisan_guidelines.pdf")
    assert len(chunks) > 1
    assert all(len(c["text"]) <= CHUNK_SIZE for c in chunks)


def test_chunks_know_their_page():
    pages = [(1, "ELIGIBILITY\n" + "alpha " * 100), (2, "beta " * 300)]
    chunks = chunk_document(pages, "pm_kisan", "PM-KISAN", "pm_kisan_guidelines.pdf")
    assert chunks[0]["page"] == 1
    assert chunks[-1]["page"] == 2


def test_chunks_carry_metadata_and_unique_ids():
    pages = [(1, "ELIGIBILITY\n" + "alpha " * 100), (2, "beta " * 300)]
    chunks = chunk_document(pages, "pm_kisan", "PM-KISAN", "pm_kisan_guidelines.pdf")
    first = chunks[0]
    assert first["scheme_id"] == "pm_kisan"
    assert first["source"] == "pm_kisan_guidelines.pdf"
    assert first["context"].startswith("Scheme: PM-KISAN")
    assert len({c["chunk_id"] for c in chunks}) == len(chunks)

def test_invented_introduction_heading_is_not_added_to_the_text():
    pages = [(1, "Scheme title\nA short note.\nBENEFITS\n" + "Rs 6000 per year paid in three instalments. " * 10)]
    sections = merge_small_sections(split_sections(pages))
    assert len(sections) == 1
    assert "Introduction" not in sections[0]["text"]
    assert sections[0]["text"].startswith("Scheme title")