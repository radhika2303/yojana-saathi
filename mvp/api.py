"""FastAPI backend for Yojana Saathi.

Run (dev):  uvicorn api:app --reload --port 8000 --app-dir mvp
API docs:   http://localhost:8000/docs
"""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agent import run_turn
from user_profile import normalize_form_profile
from eligibility import find_schemes
from wizard_logic import FIELDS, STEPS

app = FastAPI(title="Yojana Saathi API")

MAX_SESSIONS = 500
# session_id -> {"messages": [...], "profile": {...}}. Replaced by Redis on Day 8.
SESSIONS = {}


class MatchRequest(BaseModel):
    profile: dict


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=8, max_length=64)
    message: str = Field(min_length=1, max_length=1000)


def get_session(session_id):
    if session_id not in SESSIONS:
        if len(SESSIONS) >= MAX_SESSIONS:
            SESSIONS.pop(next(iter(SESSIONS)))  # drop the oldest session
        SESSIONS[session_id] = {"messages": [], "profile": {}}
    return SESSIONS[session_id]


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/form-config")
def form_config():
    """The questions for the guided form. The frontend renders whatever is returned."""
    return {"steps": STEPS, "fields": FIELDS}


@app.post("/api/match")
def match(request: MatchRequest):
    """Rule-based eligibility. No AI involved."""
    return find_schemes(normalize_form_profile(request.profile))


@app.post("/api/chat")
def chat(request: ChatRequest):
    """AI chat. The session history is kept on the server."""
    session = get_session(request.session_id)
    messages = session["messages"]
    checkpoint = len(messages)
    messages.append({"role": "user", "content": request.message})
    try:
        reply = run_turn(messages, session["profile"])
    except Exception:
        del messages[checkpoint:]  # roll back so the history stays consistent
        raise HTTPException(
            status_code=503,
            detail="The AI is busy right now (free-tier limit). Please try again in a minute.",
        )
    return {"reply": reply, "profile": session["profile"]}


@app.delete("/api/chat/{session_id}")
def reset_chat(session_id: str):
    SESSIONS.pop(session_id, None)
    return {"status": "reset"}


# Production: serve the built React app from the same server (run `npm run build` first)
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/")
    def index():
        return FileResponse(DIST / "index.html")