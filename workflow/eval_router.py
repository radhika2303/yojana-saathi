"""Compare the rule-based router with the LLM router on labelled messages.

Usage:
    python -m workflow.eval_router         # rule-based router only (free)
    python -m workflow.eval_router --llm   # also the LLM router (14 cheap LLM calls)
"""
import argparse
import os
import time

from workflow.intents import rule_route

DELAY = float(os.getenv("EVAL_DELAY", "5"))  # seconds between LLM calls (free-tier limits)

CASES = [
    ("Main 35 saal ka kisan hoon, mujhe kaunsi schemes mil sakti hain?", "eligibility"),
    ("Which schemes am I eligible for?", "eligibility"),
    ("I am a 24 year old student, SC category, family income 2 lakh", "eligibility"),
    ("meri umar 30 hai aur main housewife hoon", "eligibility"),
    ("mere paas 2 acre zameen hai", "eligibility"),
    ("haan, income tax nahi bharta", "eligibility"),
    ("PM-KISAN mein kitne paise milte hain?", "documents"),
    ("What documents are needed for Mudra?", "documents"),
    ("Atal pension ke liye age limit kya hai?", "documents"),
    ("How do I apply for PM Vishwakarma?", "documents"),
    ("Tarun Plus ki limit?", "documents"),
    ("hello", "other"),
    ("thanks a lot", "other"),
    ("Who won the cricket world cup?", "other"),
]


def evaluate(name, route, pause=0.0):
    wrong = []
    for text, expected in CASES:
        got = route({"question": text, "history": []})["intent"]
        if got != expected:
            wrong.append((text, expected, got))
        time.sleep(pause)
    correct = len(CASES) - len(wrong)
    print(f"\n{name}: {correct}/{len(CASES)} correct")
    for text, expected, got in wrong:
        print(f"  wrong: {text[:60]!r}  expected {expected}, got {got}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true")
    args = parser.parse_args()

    evaluate("rule-based router", rule_route)
    if args.llm:
        from workflow.llm_nodes import make_llm_router
        evaluate("LLM router", make_llm_router(), pause=DELAY)


if __name__ == "__main__":
    main()