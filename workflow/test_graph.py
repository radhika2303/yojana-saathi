"""Tests for the workflow graph. No LLM and no API calls. Run: pytest workflow -v"""
from workflow.graph import BUSY_MESSAGE, build_graph


def eligibility_route(state):
    return {"intent": "eligibility", "profile_updates": {"age": 35, "occupation": "farmer"}, "reply": None}


def fake_documents(question, scheme_id=None):
    return {"answer": f"answer about {scheme_id}", "found": True,
            "sources": [{"number": 1, "source": "x.pdf", "page": 1}]}


def make_graph(route=eligibility_route, documents=fake_documents, explain=lambda state: "explained"):
    return build_graph(route, documents, explain)


def run(graph, text, thread="t1"):
    return graph.invoke({"question": text}, config={"configurable": {"thread_id": thread}})


def test_eligibility_path_runs_the_engine_and_the_explainer():
    result = run(make_graph(), "I am a farmer")
    assert result["intent"] == "eligibility"
    assert result["answer"] == "explained"
    assert result["profile"] == {"age": 35, "occupation": "farmer"}
    assert "kcc" in {s["id"] for s in result["eligibility"]["eligible"]}


def test_documents_path_uses_the_scheme_named_in_the_question():
    route = lambda state: {"intent": "documents", "profile_updates": {}, "reply": None}
    result = run(make_graph(route=route), "How much does PM-KISAN pay?")
    assert result["answer"] == "answer about pm_kisan"
    assert result["sources"][0]["source"] == "x.pdf"


def test_other_path_returns_the_reply_from_the_router():
    route = lambda state: {"intent": "other", "profile_updates": {}, "reply": "Hello there"}
    assert run(make_graph(route=route), "hi")["answer"] == "Hello there"


def test_invalid_profile_values_are_dropped():
    route = lambda state: {"intent": "eligibility", "profile_updates": {"age": 999, "occupation": "wizard"}, "reply": None}
    assert run(make_graph(route=route), "x")["profile"] == {}


def test_profile_is_remembered_within_a_thread_but_not_across_threads():
    decisions = iter([
        {"intent": "eligibility", "profile_updates": {"age": 35}, "reply": None},
        {"intent": "eligibility", "profile_updates": {}, "reply": None},
        {"intent": "eligibility", "profile_updates": {}, "reply": None},
    ])
    graph = make_graph(route=lambda state: next(decisions))
    run(graph, "I am 35", thread="a")
    assert run(graph, "anything else?", thread="a")["profile"] == {"age": 35}
    assert run(graph, "hello", thread="b")["profile"] == {}


def test_history_grows_with_every_turn():
    graph = make_graph()
    run(graph, "first")
    result = run(graph, "second")
    assert [m["role"] for m in result["history"]] == ["user", "assistant", "user", "assistant"]


def test_a_failing_router_falls_back_to_the_rule_based_router():
    def broken(state):
        raise RuntimeError("LLM down")
    result = run(make_graph(route=broken), "hello")
    assert result["intent"] == "other"
    assert "Namaste" in result["answer"]


def test_a_failing_explainer_falls_back_to_the_template():
    def broken(state):
        raise RuntimeError("LLM down")
    result = run(make_graph(explain=broken), "I am a farmer")
    assert "official website" in result["answer"]


def test_a_failing_document_qa_gives_a_friendly_message():
    def broken(question, scheme_id=None):
        raise RuntimeError("LLM down")
    route = lambda state: {"intent": "documents", "profile_updates": {}, "reply": None}
    assert run(make_graph(route=route, documents=broken), "question")["answer"] == BUSY_MESSAGE