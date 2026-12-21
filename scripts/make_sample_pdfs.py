"""Generate sample scheme PDFs, so the RAG pipeline can be tried before real PDFs are collected.

These are NOT official documents. They are built from data/schemes.json.

Usage:
    python scripts/make_sample_pdfs.py                   # create all PDFs in data/raw/
    python scripts/make_sample_pdfs.py --only pm_kisan   # create a single PDF
    python scripts/make_sample_pdfs.py --force           # overwrite existing sample PDFs
"""
import argparse
import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
SCHEMES_FILE = ROOT / "data" / "schemes.json"
RAW_DIR = ROOT / "data" / "raw"

# Add your own question and answer pairs here. They appear in the FAQ section of that PDF.
# Only add answers that are true: the RAG system will trust them.
EXTRA_FAQS = {
    "pm_kisan": [("How often is the money paid?",
                  "The Rs 6,000 per year is paid in three equal instalments of Rs 2,000.")],
    "pmfby": [("What premium do farmers pay?",
               "Farmers pay 2% for kharif crops and 1.5% for rabi crops.")],
    "apy": [("Until what age can I join?", "You can join between the ages of 18 and 40.")],
}

# Page layout (A4, in points)
PAGE_WIDTH, PAGE_HEIGHT = 595, 842
MARGIN = 56
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN
TOP, BOTTOM = 96, PAGE_HEIGHT - 60
FONT, BOLD = "helv", "hebo"
GREY, BLACK = (0.4, 0.4, 0.4), (0, 0, 0)

# kind -> (font, size, space before, indent for wrapped lines, prefix, colour)
STYLES = {
    "title": (BOLD, 20, 0, 0, "", BLACK),
    "note": (FONT, 9, 6, 0, "", GREY),
    "heading": (BOLD, 14, 22, 0, "", BLACK),
    "para": (FONT, 11, 8, 0, "", BLACK),
    "bullet": (FONT, 11, 4, 16, "- ", BLACK),
    "question": (BOLD, 11, 14, 0, "", BLACK),
    "answer": (FONT, 11, 3, 0, "", BLACK),
}

SECTOR_NAMES = {
    "agriculture": "agriculture", "pension": "pension", "insurance": "insurance",
    "workers": "workers' welfare", "women_child": "women and child welfare", "health": "health",
    "business": "business and entrepreneurship", "education": "education", "housing": "housing",
    "disability": "disability welfare",
}
OCCUPATION_NAMES = {
    "student": "student", "farmer": "farmer", "salaried": "salaried employee",
    "self_employed": "self-employed person or business owner",
    "unorganised_worker": "daily wage or unorganised worker", "street_vendor": "street vendor",
    "artisan": "artisan or craftsperson", "retired": "retired person",
    "unemployed": "person not working", "homemaker": "homemaker", "other": "other",
}
REPLACEMENTS = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}


def clean(text):
    """The built-in PDF fonts only support basic Latin characters."""
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def ensure_period(text):
    return text if text.endswith((".", "!", "?")) else text + "."


def describe_rules(rules):
    """Turn the machine-readable rules into plain English sentences."""
    lines = []
    low, high = rules.get("min_age"), rules.get("max_age")
    if low is not None and high is not None:
        lines.append(f"The applicant must be between {low} and {high} years of age.")
    elif low is not None:
        lines.append(f"The applicant must be at least {low} years old.")
    elif high is not None:
        lines.append(f"The applicant must not be older than {high} years.")
    if "gender" in rules:
        lines.append("The applicant must be " + " or ".join(rules["gender"]) + ".")
    if "marital_status" in rules:
        lines.append("The applicant's marital status must be: " + " or ".join(rules["marital_status"]) + ".")
    if "occupation" in rules:
        names = [OCCUPATION_NAMES.get(o, o) for o in rules["occupation"]]
        lines.append("The applicant must be a " + " or a ".join(names) + ".")
    if "category" in rules:
        lines.append("The applicant must belong to the category: " + " or ".join(c.upper() for c in rules["category"]) + ".")
    if "max_income" in rules:
        lines.append(f"The total yearly income of the family must not exceed Rs {rules['max_income']:,}.")
    if "max_monthly_income" in rules:
        lines.append(f"The applicant's own monthly income must not exceed Rs {rules['max_monthly_income']:,}.")
    if rules.get("income_tax_payer") is False:
        lines.append("The applicant must not pay income tax.")
    if rules.get("epfo_member") is False:
        lines.append("The applicant must not be a member of EPFO or ESIC (no PF or ESIC deduction).")
    if rules.get("has_girl_child_under_10"):
        lines.append("The applicant must have a daughter below 10 years of age.")
    if rules.get("has_disability"):
        lines.append("The applicant must have a disability.")
    return lines or ["No specific eligibility conditions are listed in this summary."]


def build_faq(scheme):
    faq = [
        (f"Who can apply for {scheme['name']}?", " ".join(describe_rules(scheme["rules"]))),
        (f"What does {scheme['name']} offer?", ensure_period(scheme["benefit"])),
        ("Which documents are needed?", ", ".join(scheme["documents"]) + "."),
    ]
    if scheme.get("extra_conditions"):
        faq.append(("Are there any additional conditions?",
                    " ".join(ensure_period(c) for c in scheme["extra_conditions"])))
    faq.append(("Where can I check the latest details?", f"On the official website: {scheme['source_url']}"))
    faq.extend(EXTRA_FAQS.get(scheme["id"], []))
    return faq


def build_blocks(scheme):
    """The content of one PDF as a list of (kind, text). A 'break' starts a new page."""
    url = scheme["source_url"]
    sector = SECTOR_NAMES.get(scheme["sector"], scheme["sector"])
    blocks = [
        ("title", scheme["name"]),
        ("note", "Sample summary generated for testing. This is not an official guideline."),
        ("heading", "1. Objective"),
        ("para", f"This document summarises the key features of {scheme['name']}, a central government "
                 f"scheme in the {sector} sector: who can apply, what the scheme offers and which "
                 f"documents are needed."),
        ("para", f"Official source: {url}. Information last verified: {scheme['last_verified']}."),
        ("break", ""),
        ("heading", "2. Benefits"),
        ("para", ensure_period(scheme["benefit"])),
        ("para", "Benefits are meant for eligible persons only. Amounts and rules can change, so please "
                 "confirm the latest details on the official website."),
        ("break", ""),
        ("heading", "3. Eligibility"),
        ("para", "A person is eligible for this scheme if all of the following conditions are met:"),
    ]
    blocks += [("bullet", line) for line in describe_rules(scheme["rules"])]
    blocks.append(("heading", "4. Exclusions and additional conditions"))
    extras = scheme.get("extra_conditions") or []
    if extras:
        blocks.append(("para", "The following conditions must also be met, but they are checked at the time of application:"))
        blocks += [("bullet", ensure_period(c)) for c in extras]
    else:
        blocks.append(("para", "No additional conditions are listed in this summary."))
    blocks += [("break", ""), ("heading", "5. Documents required")]
    blocks += [("bullet", d) for d in scheme["documents"]]
    blocks.append(("heading", "6. How to apply"))
    steps = [
        "Check that you meet the eligibility conditions in section 3 and the additional conditions in section 4.",
        "Collect the documents listed in section 5.",
        f"Visit the official website ({url}) or your nearest bank branch or Common Service Centre (CSC) for help with the application.",
        "Fill in the application form and submit it with the documents.",
        "Keep the acknowledgement or receipt number safely for future reference.",
    ]
    blocks += [("bullet", f"Step {i}: {step}") for i, step in enumerate(steps, start=1)]
    blocks.append(("para", "The exact process can differ by scheme and by state. Please follow the instructions on the official website."))
    blocks += [("break", ""), ("heading", "7. Frequently asked questions")]
    for question, answer in build_faq(scheme):
        blocks += [("question", "Q: " + question), ("answer", "A: " + answer)]
    return blocks


def wrap(text, font, size, width):
    """Split text into lines that fit the given width."""
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if pymupdf.get_text_length(trial, fontname=font, fontsize=size) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def layout(blocks):
    """Place the text on pages. Returns a list of pages; each page is a list of drawing items."""
    pages, items, y = [], [], TOP

    def start_new_page():
        nonlocal items, y
        pages.append(items)
        items, y = [], TOP

    for kind, text in blocks:
        if kind == "break":
            start_new_page()
            continue
        font, size, space_before, indent, prefix, color = STYLES[kind]
        if items:
            y += space_before
        for number, line in enumerate(wrap(clean(prefix + text), font, size, CONTENT_WIDTH - indent)):
            if y + size > BOTTOM:  # no room left: continue on a new page
                start_new_page()
            items.append((MARGIN if number == 0 else MARGIN + indent, y, line, font, size, color))
            y += size + 4
    pages.append(items)
    return pages


def write_pdf(path, scheme):
    pages = layout(build_blocks(scheme))
    total = len(pages)
    doc = pymupdf.open()
    doc.set_metadata({"title": scheme["name"], "author": "Yojana Saathi (sample document)"})
    for number, items in enumerate(pages, start=1):
        page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
        # The same header and footer on every page, like real documents have
        page.insert_text((MARGIN, 44), clean(f"Yojana Saathi sample document | {scheme['name']}"),
                         fontname=FONT, fontsize=9, color=GREY)
        page.insert_text((MARGIN, PAGE_HEIGHT - 30), f"Page {number} of {total}",
                         fontname=FONT, fontsize=9, color=GREY)
        for x, y, text, font, size, color in items:
            page.insert_text((x, y), text, fontname=font, fontsize=size, color=color)
    doc.save(str(path))
    doc.close()
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="create the PDF for one scheme id only")
    parser.add_argument("--force", action="store_true", help="overwrite existing sample PDFs")
    args = parser.parse_args()

    schemes = json.loads(SCHEMES_FILE.read_text(encoding="utf-8"))
    if args.only:
        schemes = [s for s in schemes if s["id"] == args.only]
        if not schemes:
            raise SystemExit(f"No scheme with id '{args.only}' in schemes.json")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    created = 0
    for scheme in schemes:
        path = RAW_DIR / f"{scheme['id']}_sample.pdf"
        if path.exists() and not args.force:
            print(f"  skipped (already exists)  {path.name}")
            continue
        pages = write_pdf(path, scheme)
        created += 1
        print(f"  created  {path.name}  ({pages} pages)")
    print(f"\nDone: {created} PDFs created in {RAW_DIR}")


if __name__ == "__main__":
    main()