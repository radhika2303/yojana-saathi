"""Tests for the form definition. Run: pytest mvp -v"""
import os

os.environ.setdefault("GEMINI_API_KEY", "test-key")  # llm.py needs a key at import time

from agent import PROFILE_FIELDS  # noqa: E402
from eligibility import RANGE_RULES, SCHEMES  # noqa: E402
from wizard_logic import FIELDS, STEPS, simulate_form  # noqa: E402


def asked_fields():
    return {name for step in STEPS for name in step["fields"]}


def test_every_step_field_is_defined():
    assert asked_fields() <= set(FIELDS)


def test_form_asks_every_field_the_engine_needs():
    needed = set()
    for scheme in SCHEMES:
        for rule in scheme["rules"]:
            needed.add(RANGE_RULES[rule][0] if rule in RANGE_RULES else rule)
    assert needed <= asked_fields(), f"Form never asks: {needed - asked_fields()}"


def test_form_and_chat_use_the_same_occupations():
    form_values = {o["value"] for o in FIELDS["occupation"]["options"]}
    assert form_values == set(PROFILE_FIELDS["occupation"]["enum"])


def test_form_and_chat_use_the_same_categories():
    form_values = {o["value"] for o in FIELDS["category"]["options"]}
    assert form_values == set(PROFILE_FIELDS["category"]["enum"])


def test_simulate_form_asks_all_questions():
    asked, profile = simulate_form({"age": 30, "unknown": 1})
    assert asked == len(asked_fields())
    assert profile == {"age": 30}