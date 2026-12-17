"""Tests for the form definition. Run: pytest mvp -v"""
from eligibility import RANGE_RULES, SCHEMES
from user_profile import PROFILE_FIELDS
from wizard_logic import FIELDS, STEPS, is_visible, simulate_form

# Engine fields that the form fills in indirectly: target -> form fields it comes from
DERIVED = {"has_girl_child_under_10": {"has_children", "children"}}


def asked_fields():
    return {name for step in STEPS for name in step["fields"]}


def covered_fields():
    fields = asked_fields()
    for target, sources in DERIVED.items():
        if sources <= fields:
            fields.add(target)
    return fields


def engine_fields():
    needed = set()
    for scheme in SCHEMES:
        for rule in scheme["rules"]:
            needed.add(RANGE_RULES[rule][0] if rule in RANGE_RULES else rule)
    return needed


def test_every_step_field_is_defined():
    assert asked_fields() <= set(FIELDS)


def test_form_covers_every_field_the_engine_needs():
    missing = engine_fields() - covered_fields()
    assert not missing, f"The form never asks: {missing}"


def test_chat_can_extract_every_field_the_engine_needs():
    assert engine_fields() <= set(PROFILE_FIELDS)


def test_form_and_chat_use_the_same_options():
    for name in ("occupation", "category", "gender", "marital_status"):
        form_values = {o["value"] for o in FIELDS[name]["options"]}
        assert form_values == set(PROFILE_FIELDS[name]["enum"]), name


def test_tax_question_is_hidden_for_students():
    field = FIELDS["income_tax_payer"]
    assert not is_visible(field, {"occupation": "student"})
    assert is_visible(field, {"occupation": "salaried"})
    assert is_visible(field, {})  # occupation was skipped: still ask


def test_pf_and_monthly_income_are_only_for_unorganised_workers():
    for name in ("epfo_member", "monthly_income"):
        assert is_visible(FIELDS[name], {"occupation": "artisan"})
        assert not is_visible(FIELDS[name], {"occupation": "salaried"})
        assert not is_visible(FIELDS[name], {})


def test_children_questions_follow_marital_status():
    assert not is_visible(FIELDS["has_children"], {"marital_status": "single"})
    assert is_visible(FIELDS["has_children"], {"marital_status": "married"})
    assert not is_visible(FIELDS["children"], {"has_children": False})
    assert is_visible(FIELDS["children"], {"has_children": True})


def test_form_asks_fewer_questions_for_a_single_student():
    student, _ = simulate_form({"occupation": "student", "marital_status": "single"})
    artisan, _ = simulate_form({"occupation": "artisan", "marital_status": "married",
                                "has_children": True})
    assert student < artisan