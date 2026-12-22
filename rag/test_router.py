"""Tests for scheme detection. Run: pytest rag -v"""
from rag.router import detect_scheme


def test_scheme_name_in_english():
    assert detect_scheme("How much money does PM-KISAN give per year?") == "pm_kisan"


def test_scheme_name_in_hinglish():
    assert detect_scheme("Widow pension ke liye kaun se documents lagte hain?") == "ignwps"


def test_scheme_name_in_hindi():
    assert detect_scheme("अटल पेंशन योजना में कितनी उम्र तक शामिल हो सकते हैं?") == "apy"


def test_no_scheme_name_gives_none():
    assert detect_scheme("Who can apply for a pension?") is None


def test_two_schemes_give_none():
    assert detect_scheme("Compare Mudra and Svanidhi") is None


def test_short_alias_needs_word_boundaries():
    assert detect_scheme("Do capybara farms get a loan?") is None