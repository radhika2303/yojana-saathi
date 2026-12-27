"""Rule-based routing and a template answer. No LLM.

This is the baseline that the AI router (C14) has to beat.
"""

ELIGIBILITY_WORDS = (
    "eligible", "eligibility", "qualify", "which scheme", "what scheme", "any scheme",
    "kaunsi scheme", "kaun si scheme", "kaunsi yojana", "kaun si yojana",
    "mil sakti", "mil sakta", "milegi",
)
GREETINGS = ("hello", "hi", "hey", "namaste", "namaskar", "thanks", "thank", "dhanyavaad", "shukriya")
GREETING_REPLY = ("Namaste! Tell me about yourself and I will find government schemes for you, "
                  "or ask me about any scheme.")


def rule_route(state):
    """Decide what the user wants using simple keyword rules."""
    text = state["question"].lower().strip()
    words = text.split()

    if words and words[0].strip("!,.") in GREETINGS and len(words) <= 4:
        return {"intent": "other", "profile_updates": {}, "reply": GREETING_REPLY}
    if any(word in text for word in ELIGIBILITY_WORDS):
        return {"intent": "eligibility", "profile_updates": {}, "reply": None}
    return {"intent": "documents", "profile_updates": {}, "reply": None}


def template_explanation(state):
    """Plain English summary of the eligibility result, without an LLM."""
    result = state["eligibility"]
    lines = []
    if result["eligible"]:
        lines.append(f"You may be eligible for {len(result['eligible'])} schemes:")
        for scheme in result["eligible"]:
            lines.append(f"- {scheme['name']}: {scheme['benefit']}")
    else:
        lines.append("I could not confirm any scheme yet.")
    if result["questions_to_ask"]:
        questions = "; ".join(q["question"] for q in result["questions_to_ask"][:2])
        lines.append(f"To find more schemes, please tell me: {questions}")
    lines.append("Please confirm the details on the official website.")
    return "\n".join(lines)