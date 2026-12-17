"""Tests for the eligibility engine. Run: pytest mvp -v"""
from eligibility import SCHEMES_BY_ID, check_scheme, find_schemes


def status(profile, scheme_id):
    return check_scheme(profile, SCHEMES_BY_ID[scheme_id])["status"]


def test_farmer_gets_pm_kisan():
    profile = {"occupation": "farmer", "income_tax_payer": False}
    assert status(profile, "pm_kisan") == "eligible"


def test_tax_paying_farmer_not_eligible_for_pm_kisan():
    profile = {"occupation": "farmer", "income_tax_payer": True}
    assert status(profile, "pm_kisan") == "not_eligible"


def test_apy_age_boundary():
    # 40 is allowed, 41 is not
    assert status({"age": 40, "income_tax_payer": False}, "apy") == "eligible"
    assert status({"age": 41, "income_tax_payer": False}, "apy") == "not_eligible"


def test_missing_age_gives_need_info():
    result = check_scheme({"income_tax_payer": False}, SCHEMES_BY_ID["apy"])
    assert result["status"] == "need_info"
    assert result["missing"] == ["age"]


def test_scholarship_income_limit():
    profile = {"occupation": "student", "category": "sc", "annual_family_income": 300000}
    assert status(profile, "post_matric_sc") == "not_eligible"


def test_senior_citizen_gets_vay_vandana():
    assert status({"age": 72}, "vay_vandana") == "eligible"


def test_empty_profile_asks_questions():
    result = find_schemes({})
    assert result["eligible"] == []
    assert len(result["questions_to_ask"]) > 0

def test_widow_pension_needs_a_widow():
    profile = {"age": 45, "gender": "female", "marital_status": "widowed"}
    assert status(profile, "ignwps") == "eligible"
    assert status({**profile, "marital_status": "married"}, "ignwps") == "not_eligible"


def test_disability_schemes():
    assert status({"has_disability": True, "age": 30}, "igndps") == "eligible"
    assert status({"has_disability": False}, "udid") == "not_eligible"


def test_students_are_assumed_not_to_pay_income_tax():
    result = find_schemes({"age": 20, "occupation": "student"})
    assert "apy" in {s["id"] for s in result["eligible"]}


def test_single_people_are_assumed_to_have_no_daughter():
    result = find_schemes({"marital_status": "single"})
    assert "Sukanya Samriddhi Yojana" in {s["name"] for s in result["not_eligible"]}