"""Definition of the guided form: which questions to ask, and in which steps.

The backend sends this to the React frontend (GET /api/form-config), so the questions
live in one place and the frontend simply renders whatever is defined here.
"""

STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
    "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
    "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh",
    "Uttarakhand", "West Bengal", "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir", "Ladakh",
    "Lakshadweep", "Puducherry",
]

OCCUPATION_LABELS = {
    "student": "Student",
    "salaried": "Salaried employee",
    "self_employed": "Self-employed / business owner",
    "farmer": "Farmer",
    "unorganised_worker": "Daily wage / unorganised worker",
    "street_vendor": "Street vendor",
    "artisan": "Artisan / craftsperson",
    "retired": "Retired",
    "unemployed": "Not working",
    "homemaker": "Homemaker",
    "other": "Other",
}

OCC_NO_TAX = ["student", "unemployed", "homemaker"]
OCC_UNORGANISED = ["unorganised_worker", "street_vendor", "artisan"]


def choice(label, options, **extra):
    """A question answered by tapping one option. `options` is a list of (value, label)."""
    return {"label": label, "kind": "choice",
            "options": [{"value": value, "label": text} for value, text in options], **extra}


def yes_no(label, yes_chip, no_chip, **extra):
    """A yes/no question. The chips are the short texts shown in the answers summary."""
    return {"label": label, "kind": "choice", "options": [
        {"value": True, "label": "Yes", "chip": yes_chip},
        {"value": False, "label": "No", "chip": no_chip},
    ], **extra}


# Field order matters: a question must come after the answer it depends on (show_if).
FIELDS = {
    "gender": choice("Gender", [("male", "Male"), ("female", "Female"), ("other", "Other")]),
    "age": {"label": "Age", "kind": "number", "min": 0, "max": 120,
            "placeholder": "e.g. 35", "chip_prefix": "Age "},
    "state": {"label": "State or UT", "kind": "select",
              "options": [{"value": s, "label": s} for s in STATES]},
    "category": choice("Social category", [("general", "General"), ("obc", "OBC"), ("sc", "SC"),
                                           ("st", "ST"), ("ews", "EWS")],
                       help="Needed for some scholarships. Skip if you are not sure."),
    "has_disability": yes_no("Do you have a disability?", "Has a disability", "No disability",
                             help="Most disability schemes need a certificate of 40% or more."),
    "occupation": choice("What best describes your work?", list(OCCUPATION_LABELS.items())),
    "income_tax_payer": yes_no("Do you pay income tax?", "Pays income tax", "Does not pay income tax",
                               show_if={"field": "occupation", "not_in": OCC_NO_TAX}),
    "epfo_member": yes_no("Is PF / ESIC deducted from your earnings?", "Has PF / ESIC", "No PF / ESIC",
                          show_if={"field": "occupation", "in": OCC_UNORGANISED}),
    "monthly_income": {"label": "Your own monthly income (Rs)", "kind": "number", "min": 0,
                       "placeholder": "e.g. 12000", "chip_prefix": "Monthly income Rs ",
                       "help": "Only what you earn yourself",
                       "show_if": {"field": "occupation", "in": OCC_UNORGANISED}},
    "marital_status": choice("Marital status", [("single", "Single"), ("married", "Married"),
                                                ("widowed", "Widowed"), ("divorced", "Divorced or separated")]),
    "has_children": yes_no("Do you have children under 18?", "Has children under 18",
                           "No children under 18",
                           show_if={"field": "marital_status", "in": ["married", "widowed", "divorced"]}),
    "children": {"label": "Tell us about your children", "kind": "children", "max": 6,
                 "help": "Applying for your child? Go back to the first step and enter your "
                         "child's own gender and age instead.",
                 "show_if": {"field": "has_children", "equals": True}},
    "annual_family_income": {"label": "Yearly family income (Rs)", "kind": "number", "min": 0,
                             "placeholder": "e.g. 250000", "chip_prefix": "Family income Rs ",
                             "chip_suffix": " / year",
                             "help": "Add up everyone's earnings. Example: 2.5 lakh = 250000"},
    # Not asked directly: it is derived from the children list (and the chat can extract it).
    # It is defined here so the answers summary can show it.
    "has_girl_child_under_10": yes_no("Daughter under 10?", "Daughter under 10", "No daughter under 10"),
}

STEPS = [
    {"key": "about", "title": "About you", "subtitle": "A few basics to get started.",
     "fields": ["gender", "age", "state"]},
    {"key": "background", "title": "Background", "subtitle": "Some schemes are for specific groups.",
     "fields": ["category", "has_disability"]},
    {"key": "work", "title": "Work", "subtitle": "Many schemes depend on what you do.",
     "fields": ["occupation", "income_tax_payer", "epfo_member", "monthly_income"]},
    {"key": "family", "title": "Family and income", "subtitle": "Last step.",
     "fields": ["marital_status", "has_children", "children", "annual_family_income"]},
]


def is_visible(field, answers):
    """Should this question be shown, given the answers so far? Mirrors frontend/src/visibility.js."""
    rule = field.get("show_if")
    if not rule:
        return True
    value = answers.get(rule["field"])
    if "in" in rule:
        return value in rule["in"]
    if "not_in" in rule:
        return value is None or value not in rule["not_in"]
    if "equals" in rule:
        return value == rule["equals"]
    return True


def simulate_form(truth):
    """Used by the eval: walk through the form answering from `truth`.

    Returns (number of questions the form would ask, the answers given).
    """
    answers, asked = {}, 0
    for step in STEPS:
        for name in step["fields"]:
            if is_visible(FIELDS[name], answers):
                asked += 1
                if name in truth:
                    answers[name] = truth[name]
    return asked, answers