"""Tests for the eval helpers. Run: pytest rag -v"""
import pytest
from langchain_core.documents import Document

from rag.eval_retrieval import best_threshold, is_relevant, summarise


def doc(text, scheme="pm_kisan"):
    return Document(page_content="Scheme: X | Section: Y\n" + text, metadata={"scheme_id": scheme})


def test_relevance_needs_the_right_scheme_and_the_evidence():
    question = {"scheme_id": "pm_kisan", "evidence": ["Rs 6,000"]}
    assert is_relevant(doc("Rs 6,000 per year"), question)
    assert not is_relevant(doc("Rs 6,000 per year", scheme="kcc"), question)
    assert not is_relevant(doc("nothing useful here"), question)


def test_the_header_line_is_not_searched_for_evidence():
    question = {"scheme_id": "pm_kisan", "evidence": ["Scheme: X"]}
    assert not is_relevant(doc("some body text"), question)


def test_evidence_still_matches_when_a_line_break_splits_it():
    question = {"scheme_id": "pm_kisan", "evidence": ["Rs 6,000"]}
    assert is_relevant(doc("paid Rs\n6,000 every year"), question)


def test_summarise_computes_hits_and_mrr():
    rows = [{"rank": 1}, {"rank": 3}, {"rank": None}, {"rank": 2}]
    result = summarise(rows)
    assert result["hit@1"] == 0.25
    assert result["hit@3"] == 0.75
    assert result["mrr"] == pytest.approx((1 + 1 / 3 + 1 / 2) / 4, abs=0.001)


def test_best_threshold_separates_the_two_groups():
    threshold, accepted, rejected = best_threshold([0.9, 0.85, 0.8], [0.6, 0.5])
    assert (threshold, accepted, rejected) == (0.8, 1.0, 1.0)