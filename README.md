# 📞 FrontDesk AI — a voice receptionist small businesses can actually afford

**Twilio Voice AI Hackathon 2026 · Track 1: The Voice AI Agent**

Call a phone number and talk to a receptionist that never sleeps. FrontDesk AI
answers the phone in a natural voice, **books, reschedules, and cancels
appointments**, answers common questions (hours, prices, insurance, directions),
and **texts the caller a confirmation** — all in one real-time conversation.

It's built for the after-hours and overflow calls that small clinics, salons and
local services miss every day. Those missed calls are missed revenue; FrontDesk
AI catches them.

> Twilio handles the hard real-time voice plumbing (speech-to-text, text-to-speech,
> turn-taking, barge-in). This app focuses on what the agent *says and does*.

---

## How it works

```mermaid
flowchart LR
    A[📱 Caller] -- dials --> B[Twilio Phone Number]
    B -- POST /voice --> C[FastAPI server]
    C -- TwiML: Connect ConversationRelay --> B
    B <-- live audio --> D[Twilio Conversation Relay<br/>STT + TTS + turn-taking]
    D <-- JSON over WebSocket /ws --> C
    C --> E[VoiceAgent<br/>Gemini + tool use]
    E --> F[(SQLite booking store)]
    E --> G[Twilio SMS<br/>confirmation text]
```

1. Caller dials the Twilio number → Twilio requests **`POST /voice`**.
2. We return TwiML that opens a **`<ConversationRelay>`** WebSocket to **`/ws`**.
3. Twilio streams the caller's transcribed speech to `/ws`; we send back text,
   which Twilio speaks. Gemini drives the conversation and calls booking tools.
4. On a successful booking, the caller gets an **SMS confirmation**.

### Why it should win
- **Real-time & interruptible** — the caller can talk over the agent (barge-in)
  and it stops speaking immediately.
- **Does real work** — not a demo chatbot: it reads/writes a real schedule, blocks
  taken slots, enforces opening hours and a lead-time buffer, and confirms by SMS.
- **Natural call design** — one question at a time, speaks dates/times the human
  way, never dumps a list, graceful on mis-hears.
- **Reconfigurable** — change [`app/business.py`](app/business.py) and the same
  agent becomes a salon, a law office, a repair shop.

---

## Tech stack

| Layer | Choice |
|---|---|
| Telephony / voice | **Twilio Conversation Relay** (STT, TTS, turn-taking) |
| Server | **FastAPI** + Uvicorn (async WebSocket) |
| Intelligence | **Google Gemini** (2.5 Flash) with function calling |
| Data | **SQLite** (stdlib — zero setup for judges) |
| Confirmations | **Twilio Programmable SMS** |

---

## Quick start — try the brain in 60 seconds (no phone, no Twilio)

You only need a **free Gemini API key** for this — grab one at
[aistudio.google.com/apikey](https://aistudio.google.com/apikey).

```bash
pip install -r requirements.txt
cp .env.example .env          # then put your GEMINI_API_KEY in .env
python -m scripts.seed        # optional: seed a couple of bookings
python -m scripts.chat        # chat with the receptionist in your terminal
```

Example:
```
Receptionist: Hi, thanks for calling! How can I help?
You: I need a cleaning sometime tomorrow
Receptionist: Sure! I've got tomorrow at 10:30 AM or 2:00 PM — which works?
You: 2 pm, name's Asha Rao
Receptionist: You're booked, Asha — cleaning tomorrow at 2:00 PM, confirmation BSD-0003. I'll text it to you!
```

## Full setup — take real phone calls

1. **Install & configure** (as above), then add your Twilio credentials to `.env`.
2. **Run the server:**
   ```bash
   uvicorn app.main:app --port 8080
   ```
3. **Expose it** so Twilio can reach it:
   ```bash
   ngrok http 8080
   ```
   Put the forwarding host (e.g. `abcd-1234.ngrok-free.app`) into `PUBLIC_HOST` in
   `.env`, then restart the server.
4. **Point your Twilio number at it:** in the Twilio Console → your number → *Voice
   → A call comes in* → **Webhook**, `https://<PUBLIC_HOST>/voice`, HTTP **POST**.
5. **Call the number.** 🎉

> Twilio trial accounts include free voice minutes; Conversation Relay may require
> an upgraded account / promo code (see the hackathon rules).

---

## Deploy to the cloud (Render)

This repo ships a [`render.yaml`](render.yaml) Blueprint. To host it so Twilio can
reach it without ngrok:

1. Sign in at [render.com](https://render.com) and click **New + -> Blueprint**.
2. Connect this GitHub repo. Render reads `render.yaml` and creates the web service.
3. Open the service's **Environment** tab and paste your secrets: `GEMINI_API_KEY`,
   `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`, and set
   `PUBLIC_HOST` to the service's own host (e.g. `twilio-frontdesk-ai.onrender.com`).
4. After it deploys, set your Twilio number's voice webhook to
   `https://<PUBLIC_HOST>/voice` (POST), then call the number.

> Render's free tier sleeps after ~15 min idle and cold-starts in ~1 min — open the
> service URL once to wake it right before a live demo call.

See [`VIDEO_SCRIPT.md`](VIDEO_SCRIPT.md) for a word-for-word recording script.

## Other hosting options

Conversation Relay needs a public **WebSocket** endpoint. Any of these work:

### Easiest for recording the demo: run locally + ngrok (no cloud account)
```bash
uvicorn app.main:app --port 8080          # terminal 1 (needs your .env filled in)
ngrok http 8080                            # terminal 2
```
Put the ngrok host into `PUBLIC_HOST`, restart the server, point the Twilio webhook
at `https://<ngrok-host>/voice`, and call the number. Your laptop must stay on and
online while judges might call, so use a cloud host (below) for the judging window.

### Railway (cloud, WebSocket-friendly)
This repo ships a [`Procfile`](Procfile) and [`railway.json`](railway.json).
1. Sign in at [railway.app](https://railway.app) with GitHub.
2. **New Project -> Deploy from GitHub repo** -> pick `twilio-frontdesk-ai`.
3. In the service's **Variables** tab, add: `GEMINI_API_KEY`, `TWILIO_ACCOUNT_SID`,
   `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`, and `PUBLIC_HOST` (set it to the
   domain Railway gives you under **Settings -> Networking -> Generate Domain**).
4. Point the Twilio webhook at `https://<your-railway-domain>/voice` (POST).

### Fly.io
Also works (WebSocket support, free allowance). Use the same `Procfile` start
command; run `fly launch` and set the same environment variables with `fly secrets set`.

## For judges

- **Dial:** `+1 (XXX) XXX-XXXX`  ← _put your live Twilio number here before submitting_
- Try: *"Do you take Delta Dental?"*, *"Book me a whitening this Thursday"*,
  *"Cancel BSD-0001"*, or talk over the agent to test barge-in.
- Code is public under the MIT license (see [`LICENSE`](LICENSE)).

## Project structure

```
app/
  main.py       FastAPI: /voice TwiML + /ws Conversation Relay WebSocket
  agent.py      VoiceAgent: Gemini + tool-use loop
  prompts.py    System prompt + tool schemas
  booking.py    SQLite availability + book/cancel logic
  business.py   The business profile (edit this to re-skin the agent)
  notify.py     Twilio SMS confirmation (optional, degrades gracefully)
scripts/
  chat.py       Terminal simulator (no phone needed)
  seed.py       Seed demo bookings
tests/
  test_booking.py   Booking-engine unit tests (pytest)
```

## Tests

```bash
python -m pytest -q
```

---

## 🎬 3-minute demo video script (Twilio requires < 3 min, live call in first 15s)

1. **0:00–0:15** — Phone on screen. Dial the number. Agent greets you. *(Hook the
   judge with a working call immediately, per Twilio's advice.)*
2. **0:15–1:15** — Book an appointment end to end: ask for a service, hear 2–3
   real times, pick one, give your name, get the spoken confirmation number.
   Show the **SMS** arriving.
3. **1:15–1:45** — Ask a question ("Do you take Cigna?") and **interrupt** mid-reply
   to show real-time barge-in.
4. **1:45–2:15** — Cancel a booking with its confirmation number.
5. **2:15–2:45** — 10-second architecture slide: Caller → Twilio Conversation Relay
   → FastAPI `/ws` → Gemini + tools → SQLite + SMS.
6. **2:45–3:00** — One line on impact: *"Every missed call is missed revenue —
   FrontDesk AI answers them, 24/7, for the price of a phone number."*

Record the call audio clearly; keep the written team story for the Devpost
description, not the video.

---

Built by **Manohar Kumar Sah** for the Twilio Voice AI Hackathon 2026.
