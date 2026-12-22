"""Measure retrieval quality. Uses no LLM, so it is fast and uses no API quota.

Usage:
    python -m rag.eval_retrieval                  # run every variant, print a comparison table
    python -m rag.eval_retrieval --only vector    # run one variant
    python -m rag.eval_retrieval --show-misses    # also list the questions that failed
    python -m rag.eval_retrieval --markdown       # print the table as Markdown (for the README)
"""
import argparse
import json

from rag.config import ROOT, TOP_K
from rag.retrieval import search

QUESTIONS_FILE = ROOT / "eval" / "rag_questions.json"
RESULTS_FILE = ROOT / "eval" / "rag_results.json"

# Each variant is a set of options passed to rag.retrieval.search().
VARIANTS = {
    "vector": {"mode": "vector", "rerank": False, "auto_filter": False},
    "bm25": {"mode": "bm25", "rerank": False, "auto_filter": False},
    "hybrid": {"mode": "hybrid", "rerank": False, "auto_filter": False},
    "hybrid+filter": {"mode": "hybrid", "rerank": False, "auto_filter": True},
    "hybrid+rerank": {"mode": "hybrid", "rerank": True, "auto_filter": False},
    "hybrid+filter+rerank": {"mode": "hybrid", "rerank": True, "auto_filter": True},
}


def normalize(text):
    return " ".join(text.lower().split())


def chunk_body(doc):
    """The chunk text without the 'Scheme: ... | Section: ...' header line, normalised."""
    return normalize(doc.page_content.split("\n", 1)[-1])


def is_relevant(doc, question):
    """A chunk is relevant if it belongs to the right scheme and contains the evidence text."""
    if doc.metadata["scheme_id"] != question["scheme_id"]:
        return False
    body = chunk_body(doc)
    return any(normalize(evidence) in body for evidence in question["evidence"])


def evaluate(options, questions, k):
    """Run every question. rank is the position of the first relevant chunk (None if missing)."""
    rows = []
    for question in questions:
        docs = search(question["question"], k=k, **options)
        rank = None
        if "evidence" in question:
            rank = next((i for i, d in enumerate(docs, start=1) if is_relevant(d, question)), None)
        top = docs[0].metadata if docs else {}
        rows.append({
            "id": question["id"], "language": question["language"], "question": question["question"],
            "expected": question.get("scheme_id"), "rank": rank,
            "top1_scheme": top.get("scheme_id"), "top1_section": top.get("section"),
            "top1_similarity": top.get("similarity"), "top1_rerank": top.get("rerank_score"),
        })
    return rows


def summarise(rows):
    """Hit@k = share of questions with a relevant chunk in the top k. MRR rewards a higher rank."""
    total = len(rows)

    def hit(limit):
        return sum(1 for r in rows if r["rank"] and r["rank"] <= limit) / total

    mrr = sum(1 / r["rank"] for r in rows if r["rank"]) / total
    return {"hit@1": round(hit(1), 3), "hit@3": round(hit(3), 3),
            "hit@5": round(hit(5), 3), "mrr": round(mrr, 3)}


def best_threshold(accepted_scores, rejected_scores):
    """The score threshold that keeps the answerable questions and rejects the off-topic ones.

    Returns (threshold, share of answerable accepted, share of off-topic rejected).
    """
    best = None
    for threshold in sorted(set(accepted_scores + rejected_scores)):
        accepted = sum(s >= threshold for s in accepted_scores) / len(accepted_scores)
        rejected = sum(s < threshold for s in rejected_scores) / len(rejected_scores)
        if best is None or accepted + rejected > best[0]:
            best = (accepted + rejected, threshold, accepted, rejected)
    return best[1], round(best[2], 3), round(best[3], 3)


def calibrate(options, answer_rows, off_topic, k):
    """Compare top-1 scores of answerable and off-topic questions, to choose a NOT_FOUND threshold."""
    off_rows = evaluate(options, off_topic, k)
    report = {}
    for field in ("top1_similarity", "top1_rerank"):
        accepted = [r[field] for r in answer_rows if r[field] is not None]
        rejected = [r[field] for r in off_rows if r[field] is not None]
        if accepted and rejected:
            threshold, accept_rate, reject_rate = best_threshold(accepted, rejected)
            report[field] = {
                "threshold": threshold, "answerable_accepted": accept_rate,
                "off_topic_rejected": reject_rate,
                "answerable_lowest": min(accepted), "off_topic_highest": max(rejected),
            }
    return report


def print_misses(name, rows):
    misses = [r for r in rows if r["rank"] is None]
    print(f"\n[{name}] {len(misses)} questions without a relevant chunk in the top results")
    for r in misses:
        print(f"  {r['id']}: {r['question'][:70]}")
        print(f"        expected {r['expected']}, top result was {r['top1_scheme']} / {r['top1_section']}")


def print_table(results):
    print("\n" + "variant".ljust(24) + "hit@1  hit@3  hit@5   MRR   | hit@1 per language")
    for name, entry in results.items():
        m = entry["overall"]
        langs = "  ".join(f"{lang} {entry['by_language'][lang]['hit@1']:.2f}" for lang in sorted(entry["by_language"]))
        print(f"{name.ljust(24)}{m['hit@1']:.2f}   {m['hit@3']:.2f}   {m['hit@5']:.2f}   {m['mrr']:.2f}  | {langs}")


def print_markdown(results):
    print("\n| Retrieval variant | Hit@1 | Hit@3 | Hit@5 | MRR |")
    print("|---|---|---|---|---|")
    for name, entry in results.items():
        m = entry["overall"]
        print(f"| {name} | {m['hit@1']:.2f} | {m['hit@3']:.2f} | {m['hit@5']:.2f} | {m['mrr']:.2f} |")


def print_calibration(results):
    print("\nNOT_FOUND threshold (accepts answerable questions, rejects off-topic ones):")
    for name, entry in results.items():
        for field, c in entry.get("calibration", {}).items():
            print(f"  {name.ljust(24)} {field.ljust(16)} threshold {c['threshold']}  "
                  f"answerable kept {c['answerable_accepted']:.2f}, off-topic rejected {c['off_topic_rejected']:.2f}  "
                  f"(lowest answerable {c['answerable_lowest']}, highest off-topic {c['off_topic_highest']})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="run only this variant")
    parser.add_argument("--k", type=int, default=TOP_K)
    parser.add_argument("--show-misses", action="store_true")
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()

    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    answerable = [q for q in questions if q["type"] == "answerable"]
    off_topic = [q for q in questions if q["type"] == "off_topic"]

    results = {}
    if RESULTS_FILE.exists():
        results = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))

    for name in ([args.only] if args.only else list(VARIANTS)):
        options = VARIANTS[name]
        print(f"Running variant: {name}")
        rows = evaluate(options, answerable, args.k)
        languages = sorted({r["language"] for r in rows})
        results[name] = {
            "options": options,
            "overall": summarise(rows),
            "by_language": {lang: summarise([r for r in rows if r["language"] == lang]) for lang in languages},
            "calibration": calibrate(options, rows, off_topic, args.k),
        }
        if args.show_misses:
            print_misses(name, rows)

    RESULTS_FILE.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print_table(results)
    print_calibration(results)
    if args.markdown:
        print_markdown(results)
    print(f"\nSaved to {RESULTS_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()