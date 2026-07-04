"""
Thin HTTP wrapper around the agent so you can talk to it from your phone
(or anywhere on your Tailscale network) instead of only the terminal.

Run: uvicorn server:app --host 0.0.0.0 --port 8000
Then from any Tailscale-connected device: http://<tailscale-ip>:8000/chat
"""

import uuid
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agent import run_turn, SYSTEM_PROMPT

app = FastAPI(title="Personal Agent")

# Voice UI — served at /ui/. Put index.html in a "static" folder next to this file.
app.mount("/ui", StaticFiles(directory="static", html=True), name="static")

# In-memory session store. Fine for personal single-user use;
# swap for a real DB if you want sessions to survive a restart.
_sessions: dict[str, list] = {}


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    session_id: str


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    messages = _sessions.get(session_id) or [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.append({"role": "user", "content": req.message})

    reply, messages = run_turn(messages)
    _sessions[session_id] = messages

    return ChatResponse(reply=reply, session_id=session_id)


@app.get("/health")
def health():
    return {"status": "ok"}
