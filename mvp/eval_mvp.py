"""Evaluate the eligibility engine and the AI chat flow on 20 test profiles.

Usage:
    python mvp/eval_mvp.py            # engine check + AI chat check
    python mvp/eval_mvp.py --no-llm   # engine check only (no API calls)
"""
import json
import os
import sys
import time
from pathlib import Path

from agent import extract_profile
from eligibility import find_schemes

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "data" / "test_profiles.json").read_text(encoding="utf-8"))
DELAY = float(os.getenv("EVAL_DELAY", "4"))  # seconds between LLM calls (free-tier rate limits)
FORM_FIELD_COUNT = 13  # number of inputs in the Form tab


def norm(value):
    return str(value).strip().lower()


def eligible_ids(profile):
    return {s["id"] for s in find_schemes(profile)["eligible"]}


def ratio(numerator, denominator):
    return round(numerator / denominator, 3) if denominator else 0.0


def main():
    run_llm = "--no-llm" not in sys.argv
    rows = []
    engine_pass = 0
    tp = fp = fn = 0
    field_ok = field_total = extra_fields = exact = words = 0

    for case in CASES:
        expected_ids = set(case["expected_eligible"])
        expected_profile = case["expected_profile"]

        # Form flow (no AI): the user picks exact values, so the profile is the ground truth.
        form_ids = eligible_ids(expected_profile)
        engine_ok = form_ids == expected_ids
        engine_pass += engine_ok
        row = {"id": case["id"], "engine_ok": engine_ok}
        if not engine_ok:
            print(f"{case['id']} ENGINE MISMATCH engine={sorted(form_ids)} expected={sorted(expected_ids)}")

        if run_llm:
            extracted = extract_profile(case["text"])

            for key, value in expected_profile.items():
                field_total += 1
                field_ok += norm(extracted.get(key)) == norm(value)

            extra = set(extracted) - set(expected_profile)
            extra_fields += len(extra)

            got = eligible_ids(extracted)
            tp += len(got & expected_ids)
            fp += len(got - expected_ids)
            fn += len(expected_ids - got)
            ok = got == expected_ids
            exact += ok
            words += len(case["text"].split())

            row.update({"chat_ok": ok, "extracted": extracted, "extra_fields": sorted(extra),
                        "got": sorted(got), "expected": sorted(expected_ids)})
            print(f"{case['id']} {'PASS' if ok else 'FAIL'} extra_fields={sorted(extra)}")
            if not ok:
                print(f"     extracted={extracted}")
                print(f"     missing ={sorted(expected_ids - got)}  unexpected={sorted(got - expected_ids)}")
            time.sleep(DELAY)

        rows.append(row)

    total = len(CASES)
    summary = {"engine_passed": f"{engine_pass}/{total}"}
    if run_llm:
        summary.update({
            "chat_field_accuracy": ratio(field_ok, field_total),
            "chat_extra_fields_total": extra_fields,
            "chat_scheme_precision": ratio(tp, tp + fp),
            "chat_scheme_recall": ratio(tp, tp + fn),
            "chat_exact_matches": f"{exact}/{total}",
            "avg_words_typed_in_chat": round(words / total, 1),
            "form_fields_to_fill": FORM_FIELD_COUNT,
        })

    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))

    out_dir = ROOT / "eval"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "results_mvp.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print("Saved to eval/results_mvp.json")


if __name__ == "__main__":
    main()