"""Tests for the rule-based router. Run: pytest workflow -v"""
from workflow.intents import rule_route, template_explanation


def route(text):
    return rule_route({"question": text, "history": []})["intent"]


def test_eligibility_questions():
    assert route("Which schemes am I eligible for?") == "eligibility"
    assert route("Main kisan hoon, mujhe kaunsi scheme mil sakti hai?") == "eligibility"


def test_scheme_questions_go_to_the_documents():
    assert route("PM-KISAN mein kitne paise milte hain?") == "documents"
    assert route("What documents are needed for Mudra?") == "documents"


def test_greetings_are_small_talk():
    assert route("hello") == "other"
    assert route("thanks a lot") == "other"


def test_a_greeting_inside_a_real_question_is_not_small_talk():
    assert route("hi, which schemes can I get as a farmer and what documents do I need?") == "eligibility"


def test_template_mentions_schemes_and_questions():
    state = {"eligibility": {
        "eligible": [{"name": "PM-KISAN", "benefit": "Rs 6,000 per year"}],
        "questions_to_ask": [{"question": "Age"}],
    }}
    text = template_explanation(state)
    assert "PM-KISAN" in text and "Age" in text and "official website" in text