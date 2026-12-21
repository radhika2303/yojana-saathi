"""Tests for finding the scheme id from a file name. Run: pytest rag -v"""
from rag.config import RAW_DIR
from rag.ingest import infer_scheme_id

IDS = sorted(["pm_kisan", "pm_kmy", "pm_sym", "pmay_urban"], key=len, reverse=True)


def test_scheme_id_from_file_name():
    assert infer_scheme_id(RAW_DIR / "pm_kisan_guidelines.pdf", IDS) == "pm_kisan"


def test_scheme_id_from_exact_file_name():
    assert infer_scheme_id(RAW_DIR / "pm_kmy.pdf", IDS) == "pm_kmy"


def test_scheme_id_from_folder_name():
    assert infer_scheme_id(RAW_DIR / "pmay_urban" / "guide.pdf", IDS) == "pmay_urban"


def test_hyphens_are_accepted():
    assert infer_scheme_id(RAW_DIR / "pm-sym-faq.pdf", IDS) == "pm_sym"


def test_unknown_file_has_no_scheme():
    assert infer_scheme_id(RAW_DIR / "random_notes.pdf", IDS) is None