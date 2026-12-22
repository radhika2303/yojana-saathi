"""Find out which scheme a question is about, by matching scheme names. No AI involved."""
import re

ALIASES = {
    "pm_kisan": ["pm-kisan", "pm kisan", "pmkisan", "kisan samman", "पीएम किसान"],
    "pm_kmy": ["kisan maan-dhan", "kisan maandhan", "kisan maan dhan"],
    "kcc": ["kisan credit card", "kcc", "किसान क्रेडिट"],
    "pmfby": ["fasal bima", "pmfby", "crop insurance", "फसल बीमा"],
    "apy": ["atal pension", "apy", "अटल पेंशन"],
    "pmjjby": ["jeevan jyoti", "pmjjby"],
    "pmsby": ["suraksha bima", "pmsby"],
    "pm_sym": ["shram yogi", "pm-sym", "pm sym", "pmsym"],
    "eshram": ["e-shram", "eshram", "e shram"],
    "sukanya": ["sukanya", "सुकन्या"],
    "pmmvy": ["matru vandana", "pmmvy"],
    "ujjwala": ["ujjwala", "उज्ज्वला"],
    "vay_vandana": ["vay vandana"],
    "mudra": ["mudra", "मुद्रा"],
    "svanidhi": ["svanidhi", "swanidhi"],
    "vishwakarma": ["vishwakarma", "विश्वकर्मा"],
    "pmay_urban": ["awas yojana", "pmay", "आवास योजना"],
    "csss": ["central sector scholarship"],
    "ignoaps": ["old age pension", "ignoaps", "वृद्धावस्था पेंशन"],
    "ignwps": ["widow pension", "ignwps", "विधवा पेंशन"],
    "igndps": ["disability pension", "igndps", "विकलांग पेंशन"],
    "udid": ["udid"],
    "post_matric_pwd": ["scholarship for students with disabilities", "disability scholarship"],
}


def _matches(alias, text):
    # Short ASCII aliases need word boundaries: "apy" must not match inside "capybara"
    if alias.isascii() and len(alias) <= 5:
        return re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text) is not None
    return alias in text


def detect_scheme(question):
    """The scheme id if the question names exactly one scheme, otherwise None."""
    text = question.lower()
    found = {sid for sid, aliases in ALIASES.items() if any(_matches(a, text) for a in aliases)}
    return found.pop() if len(found) == 1 else None