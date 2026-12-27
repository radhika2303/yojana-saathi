"""The LLM steps of the workflow: a cheap model routes the message, a stronger model explains results."""
import json

from langchain_openai import ChatOpenAI
from openai import APIStatusError

from mvp.llm import API_KEY, BASE_URL, FALLBACK_MODEL, MODEL, ROUTER_MODEL
from mvp.user_profile import PROFILE_FIELDS

INTENTS = ("eligibility", "documents", "other")
HISTORY_MESSAGES = 6  # how much recent conversation the router sees

ROUTE_PROMPT = """You are the routing step of Yojana Saathi, an assistant for Indian government schemes.
Read the user's latest message and the recent conversation, then call the route tool.

- intent "eligibility": the user wants to know which schemes they qualify for, or is sharing personal details (age, work, income, family, ...) for that purpose, or is answering a question you asked about their situation.
- intent "documents": the user asks a factual question about a scheme: benefits, amounts, documents, how to apply, rules, deadlines.
- intent "other": greetings, thanks, or anything that is not about government schemes. Put a short friendly reply in "reply", in the same language as the user. If the topic is unrelated, say politely that you can only help with government schemes.
- Fill in a profile field only when the user clearly stated it. Never guess."""

EXPLAIN_PROMPT = """You are Yojana Saathi. Explain the eligibility result to the user, using ONLY the JSON data given.

Rules:
1. Mention each eligible scheme with its benefit and the documents needed.
2. If a scheme has extra_conditions, say clearly that these must also be met.
3. Never mention or invent a scheme that is not in the data.
4. If questions_to_ask is not empty, ask at most 2 of them at the end, in a friendly way.
5. Reply in the same language the user writes in (Hindi, Hinglish or English). Keep it simple and short.
6. End with a reminder to confirm the details on the official website."""

ROUTE_TOOL = {
    "type": "function",
    "function": {
        "name": "route",
        "description": "Report what the user wants, and any personal details they stated.",
        "parameters": {
            "type": "object",
            "properties": {
                "intent": {"type": "string", "enum": list(INTENTS)},
                "reply": {"type": "string", "description": "Only for intent 'other': a short reply to the user"},
                **PROFILE_FIELDS,
            },
            "required": ["intent"],
        },
    },
}


def make_llm(model):
    # max_retries=1: if a model keeps failing, switch to the backup quickly instead of waiting
    return ChatOpenAI(model=model, api_key=API_KEY, base_url=BASE_URL, max_retries=1, timeout=60)


def text_of(response):
    """The text of a model reply (some models return a list of content blocks)."""
    content = response.content
    if isinstance(content, str):
        return content
    return "".join(block.get("text", "") if isinstance(block, dict) else str(block) for block in content)


def make_llm_router(llm=None):
    """The router agent. `llm` can be replaced by a fake in tests."""
    if llm is None:
        cheap = make_llm(ROUTER_MODEL).bind_tools([ROUTE_TOOL], tool_choice="required")
        backup = make_llm(MODEL).bind_tools([ROUTE_TOOL], tool_choice="required")
        llm = cheap.with_fallbacks([backup], exceptions_to_handle=(APIStatusError,))

    def route(state):
        recent = state.get("history", [])[-HISTORY_MESSAGES:]
        messages = ([("system", ROUTE_PROMPT)]
                    + [(m["role"], m["content"]) for m in recent]
                    + [("human", state["question"])])
        calls = llm.invoke(messages).tool_calls
        if not calls:  # the model did not call the tool: safest default is a document question
            return {"intent": "documents", "profile_updates": {}, "reply": None}

        args = calls[0]["args"]
        intent = args.get("intent")
        return {
            "intent": intent if intent in INTENTS else "documents",
            "profile_updates": {k: v for k, v in args.items() if k in PROFILE_FIELDS},
            "reply": args.get("reply"),
        }

    return route


def make_explainer(llm=None):
    """The explainer agent. `llm` can be replaced by a fake in tests."""
    if llm is None:
        llm = make_llm(MODEL).with_fallbacks([make_llm(FALLBACK_MODEL)], exceptions_to_handle=(APIStatusError,))

    def explain(state):
        result = state["eligibility"]
        data = {
            "eligible": result["eligible"],
            "questions_to_ask": result["questions_to_ask"],
            "schemes_needing_more_info": len(result["need_info"]),
        }
        human = f"User message: {state['question']}\n\nEligibility data:\n{json.dumps(data, ensure_ascii=False)}"
        return text_of(llm.invoke([("system", EXPLAIN_PROMPT), ("human", human)]))

    return explain