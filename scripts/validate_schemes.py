"""Validate data/schemes.json. Run after every data change:

    python scripts/validate_schemes.py
"""
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "schemes.json"

REQUIRED_FIELDS = ["id", "name", "sector", "states", "benefit", "rules",
                   "documents", "source_url", "last_verified"]

# The only rules the eligibility engine understands (built on Day 2)
ALLOWED_RULES = {
    "min_age", "max_age", "max_income", "max_monthly_income",
    "occupation", "category", "gender",
    "income_tax_payer", "epfo_member", "has_girl_child_under_10",
    "is_pregnant", "owns_pucca_house", "has_lpg_connection",
}

ALLOWED_OCCUPATIONS = {"student", "farmer", "salaried", "self_employed", "street_vendor",
                       "artisan", "unorganised_worker", "unemployed", "homemaker", "other"}


def main():
    try:
        schemes = json.loads(DATA.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"Invalid JSON: {e}")
        sys.exit(1)

    errors = []
    seen_ids = set()

    for scheme in schemes:
        sid = scheme.get("id", "MISSING_ID")

        for field in REQUIRED_FIELDS:
            if field not in scheme:
                errors.append(f"{sid}: missing field '{field}'")

        if sid in seen_ids:
            errors.append(f"{sid}: duplicate id")
        seen_ids.add(sid)

        unknown = set(scheme.get("rules", {})) - ALLOWED_RULES
        if unknown:
            errors.append(f"{sid}: unknown rules {unknown}")

        bad_occupations = set(scheme.get("rules", {}).get("occupation", [])) - ALLOWED_OCCUPATIONS
        if bad_occupations:
            errors.append(f"{sid}: invalid occupation values {bad_occupations}")

        if not str(scheme.get("source_url", "")).startswith("https://"):
            errors.append(f"{sid}: source_url must start with https://")

    print(f"Checked {len(schemes)} schemes")
    if errors:
        print("Found problems:")
        for error in errors:
            print("  -", error)
        sys.exit(1)
    print("All good")


if __name__ == "__main__":
    main()