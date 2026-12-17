"""API tests. They never call the LLM, so no quota is used. Run: pytest mvp -v"""
import os

os.environ.setdefault("GEMINI_API_KEY", "test-key")  # llm.py needs a key at import time

from fastapi.testclient import TestClient  # noqa: E402

import api  # noqa: E402

client = TestClient(api.app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_form_config_has_steps_and_fields():
    data = client.get("/api/form-config").json()
    assert len(data["steps"]) == 4
    for step in data["steps"]:
        for name in step["fields"]:
            assert name in data["fields"]


def test_match_returns_expected_schemes():
    body = {"profile": {"occupation": "farmer", "income_tax_payer": False}}
    ids = {s["id"] for s in client.post("/api/match", json=body).json()["eligible"]}
    assert "pm_kisan" in ids


def test_match_ignores_invalid_values():
    body = {"profile": {"age": 999, "occupation": "wizard", "hack": "x"}}
    response = client.post("/api/match", json=body)
    assert response.status_code == 200
    assert response.json()["eligible"] == []


def test_chat_stores_history(monkeypatch):
    def fake_run_turn(messages, profile, trace=None):
        profile["age"] = 30
        messages.append({"role": "assistant", "content": "Hello"})
        return "Hello"

    monkeypatch.setattr(api, "run_turn", fake_run_turn)
    body = {"session_id": "session-ok-1", "message": "hi"}
    assert client.post("/api/chat", json=body).json() == {"reply": "Hello", "profile": {"age": 30}}
    assert len(api.SESSIONS["session-ok-1"]["messages"]) == 2


def test_chat_error_rolls_back_history(monkeypatch):
    def broken(messages, profile, trace=None):
        raise RuntimeError("LLM down")

    monkeypatch.setattr(api, "run_turn", broken)
    body = {"session_id": "session-bad-1", "message": "hi"}
    assert client.post("/api/chat", json=body).status_code == 503
    assert api.SESSIONS["session-bad-1"]["messages"] == []


def test_reset_removes_session():
    api.SESSIONS["session-reset-1"] = {"messages": [], "profile": {}}
    client.delete("/api/chat/session-reset-1")
    assert "session-reset-1" not in api.SESSIONS

def test_match_derives_daughter_from_children_list():
    body = {"profile": {"marital_status": "married", "has_children": True,
                        "children": [{"gender": "female", "age": 6}]}}
    ids = {s["id"] for s in client.post("/api/match", json=body).json()["eligible"]}
    assert "sukanya" in ids


def test_match_ignores_incomplete_children_rows():
    body = {"profile": {"marital_status": "married", "has_children": True, "children": [{}]}}
    ids = {s["id"] for s in client.post("/api/match", json=body).json()["eligible"]}
    assert "sukanya" not in ids