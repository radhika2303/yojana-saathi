"""Tests for the LLM steps, with a fake model. No API calls. Run: pytest workflow -v"""
import os

os.environ.setdefault("GEMINI_API_KEY", "test-key")  # mvp/llm.py needs a key at import time

from workflow.llm_nodes import ROUTE_TOOL, make_explainer, make_llm_router, text_of  # noqa: E402


class FakeResponse:
    def __init__(self, tool_calls=None, content=""):
        self.tool_calls = tool_calls or []
        self.content = content


class FakeLLM:
    def __init__(self, response):
        self.response = response
        self.messages = None

    def invoke(self, messages):
        self.messages = messages
        return self.response


def tool_call(**args):
    return FakeResponse(tool_calls=[{"name": "route", "args": args}])


def test_router_reads_intent_and_profile_from_the_tool_call():
    route = make_llm_router(FakeLLM(tool_call(intent="eligibility", age=35, occupation="farmer")))
    decision = route({"question": "main 35 saal ka kisan hoon", "history": []})
    assert decision == {"intent": "eligibility", "profile_updates": {"age": 35, "occupation": "farmer"}, "reply": None}


def test_router_returns_the_reply_for_small_talk():
    route = make_llm_router(FakeLLM(tool_call(intent="other", reply="Namaste!")))
    assert route({"question": "hello", "history": []})["reply"] == "Namaste!"


def test_router_defaults_to_documents_when_no_tool_is_called():
    route = make_llm_router(FakeLLM(FakeResponse(content="I am not sure")))
    assert route({"question": "?", "history": []})["intent"] == "documents"


def test_router_replaces_an_unknown_intent():
    route = make_llm_router(FakeLLM(tool_call(intent="banana")))
    assert route({"question": "?", "history": []})["intent"] == "documents"


def test_router_only_sees_the_recent_history():
    llm = FakeLLM(tool_call(intent="documents"))
    history = [{"role": "user", "content": f"m{i}"} for i in range(10)]
    make_llm_router(llm)({"question": "now", "history": history})
    assert len(llm.messages) == 1 + 6 + 1  # system prompt + 6 recent messages + the new question


def test_the_route_tool_offers_every_profile_field():
    from mvp.user_profile import PROFILE_FIELDS
    assert set(PROFILE_FIELDS) <= set(ROUTE_TOOL["function"]["parameters"]["properties"])


def test_explainer_sends_the_engine_data_and_returns_the_text():
    llm = FakeLLM(FakeResponse(content="Aap in schemes ke liye eligible hain."))
    state = {"question": "kaunsi schemes?", "eligibility": {
        "eligible": [{"name": "Kisan Credit Card"}], "questions_to_ask": [], "need_info": [1, 2]}}
    assert make_explainer(llm)(state) == "Aap in schemes ke liye eligible hain."
    assert "Kisan Credit Card" in llm.messages[1][1]


def test_text_of_joins_content_blocks():
    assert text_of(FakeResponse(content=[{"type": "text", "text": "Hello "}, {"type": "text", "text": "world"}])) == "Hello world"