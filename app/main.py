"""FastAPI server tying Twilio Conversation Relay to the Claude voice agent.

Call flow:
  1. Someone dials your Twilio number.
  2. Twilio hits POST /voice -> we return TwiML that opens a <ConversationRelay>
     WebSocket back to this server.
  3. Twilio streams the caller's speech (already transcribed) to /ws as JSON,
     and speaks whatever text we send back.
"""
from __future__ import annotations

import asyncio
import json
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, Response

from . import booking
from .agent import VoiceAgent

app = FastAPI(title="FrontDesk AI")


@app.on_event("startup")
def _startup() -> None:
    booking.init_db()


@app.get("/")
def health() -> dict:
    return {"status": "ok", "service": "FrontDesk AI voice receptionist"}


@app.post("/voice")
async def voice(request: Request) -> Response:
    """TwiML webhook Twilio calls when a call comes in."""
    public_host = os.getenv("PUBLIC_HOST", request.url.hostname or "localhost")
    ws_url = f"wss://{public_host}/ws"
    business_name = os.getenv("BUSINESS_NAME", "our office")
    greeting = (
        f"Hi, thanks for calling {business_name}! I'm the virtual receptionist. "
        f"I can book, reschedule, or answer a quick question. How can I help?"
    )
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response>"
        "<Connect>"
        f'<ConversationRelay url="{ws_url}" welcomeGreeting="{greeting}" '
        'ttsProvider="Google" voice="en-US-Neural2-F" '
        'transcriptionProvider="Google" />'
        "</Connect>"
        "</Response>"
    )
    return Response(content=twiml, media_type="text/xml")


async def _speak(ws: WebSocket, agent: VoiceAgent, user_text: str) -> None:
    """Stream the agent's reply to Twilio as spoken-text tokens."""
    try:
        async for chunk in agent.respond(user_text):
            await ws.send_text(json.dumps({"type": "text", "token": chunk, "last": False}))
        # Mark end of this turn so Twilio knows to stop speaking / start listening.
        await ws.send_text(json.dumps({"type": "text", "token": "", "last": True}))
    except asyncio.CancelledError:
        # Caller interrupted us mid-sentence; stop cleanly.
        raise
    except Exception as exc:  # pragma: no cover
        print(f"[ws] generation error: {exc}")
        await ws.send_text(
            json.dumps(
                {
                    "type": "text",
                    "token": "Sorry, something went wrong on my end. Could you repeat that?",
                    "last": True,
                }
            )
        )


@app.websocket("/ws")
async def relay(ws: WebSocket) -> None:
    await ws.accept()
    agent = VoiceAgent()
    task: asyncio.Task | None = None

    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            msg_type = data.get("type")

            if msg_type == "setup":
                agent.caller_phone = data.get("from", "")
                print(f"[ws] call from {agent.caller_phone} (session {data.get('sessionId')})")

            elif msg_type == "prompt":
                user_text = data.get("voicePrompt", "")
                print(f"[ws] caller: {user_text!r}")
                if task and not task.done():
                    task.cancel()
                task = asyncio.create_task(_speak(ws, agent, user_text))

            elif msg_type == "interrupt":
                # Caller started talking over the agent; stop the current reply.
                if task and not task.done():
                    task.cancel()

            elif msg_type == "dtmf":
                print(f"[ws] dtmf: {data.get('digit')}")

            elif msg_type == "error":
                print(f"[ws] relay error: {data}")

    except WebSocketDisconnect:
        print("[ws] caller hung up")
    finally:
        if task and not task.done():
            task.cancel()
