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
    "farmer": "Farmer",
    "salaried": "Salaried employee",
    "self_employed": "Self-employed / business owner",
    "street_vendor": "Street vendor",
    "artisan": "Artisan / craftsperson",
    "unorganised_worker": "Daily wage / unorganised worker",
    "unemployed": "Not working",
    "homemaker": "Homemaker",
    "other": "Other",
}


def choice(label, options):
    """A question answered by tapping one option. `options` is a list of (value, label)."""
    return {"label": label, "kind": "choice",
            "options": [{"value": value, "label": text} for value, text in options]}


def yes_no(label, yes_chip, no_chip):
    """A yes/no question. The chips are the short texts shown in the answers summary."""
    return {"label": label, "kind": "choice", "options": [
        {"value": True, "label": "Yes", "chip": yes_chip},
        {"value": False, "label": "No", "chip": no_chip},
    ]}


FIELDS = {
    "age": {"label": "Age", "kind": "number", "min": 0, "max": 120,
            "placeholder": "e.g. 35", "chip_prefix": "Age "},
    "gender": choice("Gender", [("male", "Male"), ("female", "Female"), ("other", "Other")]),
    "state": {"label": "State or UT", "kind": "select",
              "options": [{"value": s, "label": s} for s in STATES]},
    "occupation": choice("What best describes your work?", list(OCCUPATION_LABELS.items())),
    "annual_family_income": {
        "label": "Yearly family income (Rs)", "kind": "number", "min": 0,
        "placeholder": "e.g. 250000", "chip_prefix": "Family income Rs ", "chip_suffix": " / year",
        "help": "Add up everyone's earnings. Example: 2.5 lakh = 250000"},
    "monthly_income": {
        "label": "Your own monthly income (Rs)", "kind": "number", "min": 0,
        "placeholder": "e.g. 12000", "chip_prefix": "Monthly income Rs ",
        "help": "Only what you earn yourself"},
    "income_tax_payer": yes_no("Do you pay income tax?", "Pays income tax", "Does not pay income tax"),
    "epfo_member": yes_no("Is PF / ESIC deducted from your salary?", "Has PF / ESIC", "No PF / ESIC"),
    "has_girl_child_under_10": yes_no("Do you have a daughter under 10 years old?",
                                      "Daughter under 10", "No daughter under 10"),
    "is_pregnant": yes_no("Are you currently pregnant?", "Pregnant", "Not pregnant"),
    "category": choice("Social category", [("general", "General"), ("obc", "OBC"),
                                            ("sc", "SC"), ("st", "ST"), ("ews", "EWS")]),
    "owns_pucca_house": yes_no("Does your family own a pucca house anywhere in India?",
                               "Owns a pucca house", "No pucca house"),
    "has_lpg_connection": yes_no("Does your household have an LPG gas connection?",
                                 "Has LPG connection", "No LPG connection"),
}

STEPS = [
    {"key": "about", "title": "About you", "subtitle": "A few basics to get started.",
     "fields": ["age", "gender", "state"]},
    {"key": "work", "title": "Work and income", "subtitle": "Many schemes depend on these.",
     "fields": ["occupation", "annual_family_income", "monthly_income"]},
    {"key": "tax", "title": "Tax and PF", "subtitle": "Some schemes exclude taxpayers and PF members.",
     "fields": ["income_tax_payer", "epfo_member"]},
    {"key": "family", "title": "Family", "subtitle": "For schemes about mothers, daughters and students.",
     "fields": ["has_girl_child_under_10", "is_pregnant", "category"]},
    {"key": "home", "title": "Home", "subtitle": "Housing and household schemes.",
     "fields": ["owns_pucca_house", "has_lpg_connection"]},
]


def simulate_form(truth):
    """Used by the eval: the form always asks every question.

    Returns (number of questions asked, the profile the form would produce).
    """
    asked = sum(len(step["fields"]) for step in STEPS)
    return asked, {k: v for k, v in truth.items() if k in FIELDS}