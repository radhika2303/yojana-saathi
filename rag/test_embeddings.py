"""Slow tests that run the real embedding model. Run: pytest rag -m slow -v"""
import pytest

from rag.embeddings import get_embeddings


@pytest.mark.slow
def test_hindi_question_is_closest_to_the_matching_english_passage():
    embeddings = get_embeddings()
    passages = [
        "Rs 6,000 per year is paid in three instalments to farmer families.",
        "A passport size photograph is required for the application.",
        "The pension starts after the age of 60.",
    ]
    vectors = embeddings.embed_documents(passages)
    query = embeddings.embed_query("किसान परिवार को साल में कितने रुपये मिलते हैं?")

    scores = [sum(a * b for a, b in zip(query, vector)) for vector in vectors]
    assert scores.index(max(scores)) == 0