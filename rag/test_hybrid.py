"""Tests for tokenizing and rank fusion. Run: pytest rag -v"""
from rag.hybrid import reciprocal_rank_fusion, tokenize


def test_tokenize_lowercases_and_splits_words():
    assert tokenize("Tarun Plus: Rs 20 lakh") == ["tarun", "plus", "rs", "20", "lakh"]


def test_tokenize_keeps_hindi_words_whole():
    assert tokenize("किसान को पैसा") == ["किसान", "को", "पैसा"]


def test_fusion_rewards_chunks_that_both_lists_like():
    # b is 2nd in one list and 1st in the other, so it beats a, which is first in only one list
    assert reciprocal_rank_fusion([["a", "b", "c"], ["b", "c", "d"]]) == ["b", "c", "a", "d"]


def test_fusion_keeps_chunks_that_only_one_list_has():
    assert set(reciprocal_rank_fusion([["a"], ["b"]])) == {"a", "b"}