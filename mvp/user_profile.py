"""The user profile: which fields exist, how they are validated, and form helpers.

Kept free of any LLM code so it can be imported anywhere (API, tests, agent).
"""

PROFILE_FIELDS = {
    "age": {"type": "integer", "description": "Age in years"},
    "gender": {"type": "string", "enum": ["male", "female", "other"]},
    "state": {"type": "string", "description": "Full Indian state name in English, e.g. 'Uttar Pradesh'"},
    "category": {"type": "string", "enum": ["general", "obc", "sc", "st", "ews"]},
    "has_disability": {"type": "boolean", "description": "True if the user has a disability"},
    "occupation": {
        "type": "string",
        "enum": ["student", "farmer", "salaried", "self_employed", "street_vendor",
                 "artisan", "unorganised_worker", "retired", "unemployed", "homemaker", "other"],
        "description": "unorganised_worker = daily wage labourer, domestic worker, rickshaw/auto "
                       "driver, construction worker. artisan = carpenter, blacksmith, tailor, potter "
                       "and similar craftspeople. retired = no longer working. "
                       "unemployed = not working at all",
    },
    "income_tax_payer": {"type": "boolean"},
    "epfo_member": {"type": "boolean", "description": "True if PF/ESIC is deducted from salary"},
    "monthly_income": {"type": "integer", "description": "The user's own monthly income in rupees"},
    "annual_family_income": {"type": "integer",
                             "description": "Total yearly family income in rupees. 2.5 lakh = 250000"},
    "marital_status": {"type": "string", "enum": ["single", "married", "widowed", "divorced"]},
    "has_girl_child_under_10": {"type": "boolean"},
}


def clean_update(args):
    """Validate LLM or form output: fix types and drop invalid values."""
    clean = {}
    for field, value in args.items():
        spec = PROFILE_FIELDS.get(field)
        if spec is None or value is None:
            continue  # unknown field or empty value
        try:
            if spec["type"] == "integer":
                value = int(value)
            elif spec["type"] == "boolean" and isinstance(value, str):
                value = value.strip().lower() in ("true", "yes")
            elif spec["type"] == "string":
                value = str(value).strip()
        except (ValueError, TypeError):
            continue
        if "enum" in spec and value not in spec["enum"]:
            continue
        if field == "age" and not (0 <= value <= 120):
            continue
        if field.endswith("income") and value < 0:
            continue
        clean[field] = value
    return clean


def normalize_form_profile(raw):
    """Turn raw answers from the guided form into a clean profile for the engine.

    The form asks about children (has_children + a list of children), while the
    engine needs one fact: does the user have a daughter under 10?
    """
    profile = clean_update({k: v for k, v in raw.items() if k in PROFILE_FIELDS})

    if raw.get("has_children") is False:
        profile["has_girl_child_under_10"] = False
    elif isinstance(raw.get("children"), list):
        children = [
            c for c in raw["children"]
            if isinstance(c, dict)
            and c.get("gender") in ("male", "female", "other")
            and isinstance(c.get("age"), int) and not isinstance(c.get("age"), bool)
            and 0 <= c["age"] <= 17
        ]
        if children:  # ignore rows that are still incomplete
            profile["has_girl_child_under_10"] = any(
                c["gender"] == "female" and c["age"] < 10 for c in children
            )
    return profile