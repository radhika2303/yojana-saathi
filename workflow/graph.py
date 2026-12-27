"""The LangGraph workflow: route the message, then run the eligibility engine or the document Q&A."""
import logging

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from mvp.eligibility import find_schemes
from mvp.user_profile import clean_update
from rag.router import detect_scheme
from workflow.intents import rule_route, template_explanation
from workflow.state import State

log = logging.getLogger(__name__)

BUSY_MESSAGE = "The AI service is busy right now. Please try again in a minute."
OTHER_REPLY = ("I can help you find government schemes and answer questions about them. "
               "Tell me about yourself, or ask about a scheme.")


def build_graph(route, answer_documents, explain, checkpointer=None):
    """Build the workflow.

    route(state)                       -> {"intent", "profile_updates", "reply"}
    answer_documents(question, scheme) -> {"answer", "found", "sources", ...}
    explain(state)                     -> text explaining the eligibility result
    Passing these in keeps the graph testable without any LLM.
    """

    def router_node(state):
        try:
            decision = route(state)
        except Exception:
            log.warning("The router failed, using the rule-based router", exc_info=True)
            decision = rule_route(state)
        profile = {**state.get("profile", {}), **clean_update(decision.get("profile_updates") or {})}
        return {
            "intent": decision["intent"],
            "reply": decision.get("reply"),
            "profile": profile,
            "scheme_id": detect_scheme(state["question"]),
            "history": [{"role": "user", "content": state["question"]}],
        }

    def pick_branch(state):
        return state["intent"] if state["intent"] in ("eligibility", "documents") else "other"

    def eligibility_engine(state):
        return {"eligibility": find_schemes(state.get("profile", {}))}

    def explain_results(state):
        try:
            text = explain(state)
        except Exception:
            log.warning("The explainer failed, using the template answer", exc_info=True)
            text = template_explanation(state)
        return {"answer": text, "sources": [], "history": [{"role": "assistant", "content": text}]}

    def document_qa(state):
        try:
            result = answer_documents(state["question"], state.get("scheme_id"))
        except Exception:
            log.warning("The document Q&A failed", exc_info=True)
            result = {"answer": BUSY_MESSAGE, "found": False, "sources": []}
        return {"rag": result}

    def format_documents(state):
        rag = state["rag"]
        return {"answer": rag["answer"], "sources": rag["sources"],
                "history": [{"role": "assistant", "content": rag["answer"]}]}

    def small_talk(state):
        text = state.get("reply") or OTHER_REPLY
        return {"answer": text, "sources": [], "history": [{"role": "assistant", "content": text}]}

    builder = StateGraph(State)
    builder.add_node("router", router_node)
    builder.add_node("eligibility_engine", eligibility_engine)
    builder.add_node("explain_results", explain_results)
    builder.add_node("document_qa", document_qa)
    builder.add_node("format_documents", format_documents)
    builder.add_node("small_talk", small_talk)

    builder.add_edge(START, "router")
    builder.add_conditional_edges("router", pick_branch, {
        "eligibility": "eligibility_engine",
        "documents": "document_qa",
        "other": "small_talk",
    })
    builder.add_edge("eligibility_engine", "explain_results")
    builder.add_edge("document_qa", "format_documents")
    builder.add_edge("explain_results", END)
    builder.add_edge("format_documents", END)
    builder.add_edge("small_talk", END)

    return builder.compile(checkpointer=checkpointer or MemorySaver())


def build_default_graph(use_llm=False, checkpointer=None):
    """The real workflow. With use_llm=False the router and the explanation need no LLM."""
    from rag.chain import ask  # imported here: it loads the models and needs the API key

    if use_llm:
        from workflow.llm_nodes import make_explainer, make_llm_router
        route, explain = make_llm_router(), make_explainer()
    else:
        route, explain = rule_route, template_explanation
    return build_graph(route, ask, explain, checkpointer)