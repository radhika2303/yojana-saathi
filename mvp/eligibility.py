"""Eligibility engine: profile + scheme rules -> eligible / not_eligible / need_info.

No AI here. Pure Python, so results are deterministic and testable.
Usage: python mvp/eligibility.py
"""
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "schemes.json"
SCHEMES = json.loads(DATA.read_text(encoding="utf-8"))
SCHEMES_BY_ID = {s["id"]: s for s in SCHEMES}

# rule name -> (profile field to check, "min" or "max")
RANGE_RULES = {
    "min_age": ("age", "min"),
    "max_age": ("age", "max"),
    "max_income": ("annual_family_income", "max"),
    "max_monthly_income": ("monthly_income", "max"),
}

# The profile value must be one of the listed values
LIST_RULES = ["occupation", "category", "gender", "marital_status"]

# The profile value must exactly match true/false
BOOL_RULES = ["income_tax_payer", "epfo_member", "has_girl_child_under_10", "has_disability"]

# Human-readable labels, used in reasons and follow-up questions
LABELS = {
    "age": "Age",
    "state": "State",
    "gender": "Gender",
    "category": "Social category (General/OBC/SC/ST/EWS)",
    "has_disability": "Has a disability?",
    "occupation": "Occupation",
    "income_tax_payer": "Pays income tax?",
    "epfo_member": "Has PF/ESIC deducted from salary?",
    "monthly_income": "Own monthly income (Rs)",
    "annual_family_income": "Annual family income (Rs)",
    "marital_status": "Marital status",
    "has_girl_child_under_10": "Has a daughter under 10?",
}

# People who rarely pay income tax. If they did not say, we assume "no".
NO_TAX_OCCUPATIONS = {"student", "unemployed", "homemaker"}


def with_defaults(profile):
    """Fill in answers that can be safely assumed, so users are not asked needless questions.

    These are documented assumptions (listed in the README):
    - students, homemakers and non-working people are assumed not to pay income tax
    - a single person is assumed to have no daughter under 10
    """
    full = dict(profile)
    if full.get("income_tax_payer") is None and full.get("occupation") in NO_TAX_OCCUPATIONS:
        full["income_tax_payer"] = False
    if full.get("has_girl_child_under_10") is None and full.get("marital_status") == "single":
        full["has_girl_child_under_10"] = False
    return full


def check_scheme(profile, scheme):
    """Check one profile against one scheme's rules."""
    rules = scheme.get("rules", {})
    fails = []
    missing = set()

    def get(field):
        value = profile.get(field)
        if value is None:
            missing.add(field)
        return value

    # 1. State check ("ALL" means the scheme is nationwide)
    states = [s.lower() for s in scheme.get("states", ["ALL"])]
    if "all" not in states:
        state = get("state")
        if state is not None and state.lower() not in states:
            fails.append("Only available in: " + ", ".join(scheme["states"]))

    # 2. Min/max rules
    for rule, (field, kind) in RANGE_RULES.items():
        if rule not in rules:
            continue
        value = get(field)
        if value is None:
            continue
        limit = rules[rule]
        if kind == "min" and value < limit:
            fails.append(f"{LABELS[field]} must be at least {limit} (got {value})")
        if kind == "max" and value > limit:
            fails.append(f"{LABELS[field]} must be at most {limit} (got {value})")

    # 3. "One of" rules
    for field in LIST_RULES:
        if field not in rules:
            continue
        value = get(field)
        if value is not None and value not in rules[field]:
            fails.append(f"{LABELS[field]} '{value}' not allowed, must be one of: {', '.join(rules[field])}")

    # 4. True/false rules
    for field in BOOL_RULES:
        if field not in rules:
            continue
        value = get(field)
        if value is not None and value != rules[field]:
            needed = "yes" if rules[field] else "no"
            fails.append(f"{LABELS[field]} must be '{needed}'")

    if fails:
        status = "not_eligible"
    elif missing:
        status = "need_info"
    else:
        status = "eligible"

    return {"id": scheme["id"], "name": scheme["name"], "status": status,
            "reasons": fails, "missing": sorted(missing)}


def find_schemes(profile):
    """Check all schemes and build a summary for the UI and the agent."""
    profile = with_defaults(profile)
    results = [check_scheme(profile, s) for s in SCHEMES]

    eligible = []
    for r in results:
        if r["status"] == "eligible":
            s = SCHEMES_BY_ID[r["id"]]
            eligible.append({
                "id": s["id"], "name": s["name"], "sector": s["sector"],
                "benefit": s["benefit"], "documents": s["documents"],
                "extra_conditions": s.get("extra_conditions", []),
                "source_url": s["source_url"],
            })

    need_info = sorted(
        [{"id": r["id"], "name": r["name"], "missing": r["missing"],
          "missing_labels": [LABELS[f] for f in r["missing"]]}
         for r in results if r["status"] == "need_info"],
        key=lambda r: len(r["missing"]),
    )

    not_eligible = [{"name": r["name"], "reasons": r["reasons"]}
                    for r in results if r["status"] == "not_eligible"]

    # Which missing field would unlock the most schemes?
    counter = Counter(field for r in need_info for field in r["missing"])
    questions = [{"field": f, "question": LABELS[f], "unlocks_schemes": n}
                 for f, n in counter.most_common(3)]

    return {"eligible": eligible, "need_info": need_info,
            "not_eligible": not_eligible, "questions_to_ask": questions}


if __name__ == "__main__":
    demo_profiles = {
        "Farmer, 35": {"age": 35, "occupation": "farmer", "income_tax_payer": False},
        "Widow, 45": {"age": 45, "gender": "female", "marital_status": "widowed"},
        "Empty profile": {},
    }
    for title, profile in demo_profiles.items():
        result = find_schemes(profile)
        print(f"\n=== {title} ===")
        print("Eligible:", [s["name"] for s in result["eligible"]])
        print("Ask next:", [q["question"] for q in result["questions_to_ask"]])