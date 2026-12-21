"""Tests for the similarity conversion. Run: pytest rag -v"""
from rag.retrieval import similarity_from_distance


def test_identical_vectors_have_similarity_one():
    assert similarity_from_distance(0.0) == 1.0


def test_opposite_vectors_have_similarity_minus_one():
    assert similarity_from_distance(4.0) == -1.0


def test_orthogonal_unit_vectors_have_similarity_zero():
    assert similarity_from_distance(2.0) == 0.0