"""Function-calling agent: the LLM understands the user and calls tools.

Usage (terminal chat): python mvp/agent.py
"""
import json

from eligibility import find_schemes
from llm import MODEL, client
from user_profile import PROFILE_FIELDS, clean_update

# Retry automatically on rate limits (429) and temporary server errors
llm = client.with_options(max_retries=5)

MAX_STEPS = 6

SYSTEM_PROMPT = """You are "Yojana Saathi", a friendly assistant that helps people in India find government schemes they may be eligible for.

Rules:
1. Whenever the user shares a personal detail (age, occupation, income, family), call update_profile immediately.
2. NEVER decide eligibility yourself. Always call find_schemes and only report its result.
3. If information is missing, ask only 1-2 questions from "questions_to_ask", not many at once.
4. For every eligible scheme, share: name, benefit, required documents, and source_url.
5. If a scheme has "extra_conditions", clearly say these must also be met.
6. If the user asks why a scheme did not match, explain the "not_eligible" reasons in simple words.
7. Reply in the same language the user writes in (Hindi, Hinglish or English). Keep it simple.
8. Never ask for Aadhaar number, bank account number or OTP.
9. End every answer by reminding the user to confirm details on the official website."""


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "update_profile",
            "description": "Save details the user shared into their profile. "
                           "Only send fields the user clearly stated. Never guess.",
            "parameters": {"type": "object", "properties": PROFILE_FIELDS},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_schemes",
            "description": "Find eligible schemes, missing information and the best follow-up "
                           "questions for the current profile.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Optional short note on why you are checking now"},
                },
            },
        },
    },
]


def run_tool(name, args, profile):
    """Execute the tool the LLM asked for."""
    if name == "update_profile":
        update = clean_update(args)
        profile.update(update)
        return {"saved": update, "current_profile": profile}
    if name == "find_schemes":
        return find_schemes(profile)
    return {"error": f"Unknown tool '{name}'"}


def run_turn(messages, profile, trace=None):
    """Produce the full reply to one user message.

    messages: full chat history (this function appends new messages to it)
    profile:  user profile dict (update_profile modifies it)
    trace:    optional list; every tool call is recorded here (for the UI)
    """
    for _ in range(MAX_STEPS):
        response = llm.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + messages,
            tools=TOOLS,
        )
        msg = response.choices[0].message

        # No tool requested: this is the final answer
        if not msg.tool_calls:
            answer = msg.content or ""
            messages.append({"role": "assistant", "content": answer})
            return answer

        # Keep the assistant message exactly as returned. model_dump() preserves
        # extra fields such as Gemini's thought signature, which must be sent back.
        messages.append(msg.model_dump(exclude_none=True))

        # Run each requested tool and send the result back
        for call in msg.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = run_tool(call.function.name, args, profile)
            if trace is not None:
                trace.append({"tool": call.function.name, "args": args})
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

    fallback = "Sorry, I could not complete that request. Please try rephrasing."
    messages.append({"role": "assistant", "content": fallback})
    return fallback


def extract_profile(text):
    """Extract profile fields only, without a chat reply. Used by the Day 3 eval."""
    response = llm.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "Extract profile fields from the user's text. "
                                          "Only include fields that are clearly stated."},
            {"role": "user", "content": text},
        ],
        tools=[TOOLS[0]],
        tool_choice="required",  # must call a tool; update_profile is the only one offered
    )
    calls = response.choices[0].message.tool_calls or []
    if not calls:
        return {}
    return clean_update(json.loads(calls[0].function.arguments or "{}"))


if __name__ == "__main__":
    print(f"Yojana Saathi (terminal) using {MODEL}. Type 'exit' to quit.\n")
    history, profile = [], {}
    while True:
        user_text = input("You: ").strip()
        if user_text.lower() in ("exit", "quit"):
            break
        if not user_text:
            continue
        history.append({"role": "user", "content": user_text})
        trace = []
        answer = run_turn(history, profile, trace)
        for t in trace:
            print(f"   [tool] {t['tool']} {t['args']}")
        print(f"\nSaathi: {answer}\n")