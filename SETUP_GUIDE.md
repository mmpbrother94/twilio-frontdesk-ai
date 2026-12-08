# FrontDesk AI — Complete Setup & Submission Guide

A self-contained, do-it-yourself guide to take **FrontDesk AI** from code to a
live phone call to a finished **Twilio Voice AI Hackathon** submission.
You can follow this entirely on your own, start to finish.

- **Repo:** https://github.com/mmpbrother94/twilio-frontdesk-ai
- **Hackathon:** https://twilio.devpost.com  ·  **Submission deadline:** Jan 25, 2027 (5 pm PT)
- **Your Devpost draft:** already created (project "FrontDesk AI"), editable until the deadline.

> Reality check on money/timing: even if you win, prizes are announced **Feb 19,
> 2027** and paid after that — nothing arrives in December. Treat this as a
> portfolio win, not this month's income.

---

## 0. What's already done (no action needed)

- Full working app is written and pushed to the repo (FastAPI + Twilio Conversation Relay + Google Gemini + SQLite + SMS).
- Deploy configs: `render.yaml` (Render), `Procfile` + `railway.json` (Railway/Fly), and local+tunnel instructions.
- Devpost draft already filled with: project name, tagline, full story, tech tags, Track 1, submitter type, technology-requirement explanation, and the GitHub repo URL.

## What's left (this guide) — the short version

1. Get a free **Gemini API key**.
2. **Twilio**: sign up → request $25 promo → upgrade → (keep/buy a number).
3. Put your 3 secrets in `.env`.
4. Make it reachable (local **Cloudflare tunnel**, or a cloud host).
5. Point your Twilio number's **webhook** at it.
6. **Call it** and confirm it works.
7. **Record** a <3-min demo video → YouTube (Public).
8. Finish the **Devpost** fields and **Submit**.

---

## 1. Get a free Gemini API key

1. Go to **https://aistudio.google.com/apikey**
2. Click **Create API key** (sign in with Google if asked).
3. Copy the key — it starts with **`AIza...`**. Keep it private.

*(This is the free "brain" of the agent. The free tier is enough for a demo; just don't hammer it.)*

---

## 2. Twilio account, $25 promo, and upgrade

Twilio powers the phone call. **Conversation Relay (what this app uses) does NOT
work on a free trial** — you must upgrade, and the hackathon gives you $25 credit
to do it for free.

### 2a. Create the account
- Sign up at **https://www.twilio.com/try-twilio** (no credit card needed to sign up).

### 2b. Request the $25 promo code
- Fill out the credit request form: **https://forms.gle/ovVrkQKSnznaJCSC8**
- Deadline **Jan 22, 2027**. One request per person.
- ⚠️ The code arrives **by email in ~3 business days** (not instant; fulfillment paused Dec 23–Jan 4). Submit it early.

### 2c. Redeem the code & upgrade (once it arrives)
In the Twilio Console (**https://console.twilio.com**):
1. Left sidebar → **Billing** → the Overview page opens.
2. On the balance card → **Add more funds** (or **Make payment**).
3. Select the **Redeem promo code** tab.
4. Enter your code → submit.
- This upgrades the account and unlocks Conversation Relay plus bonus free voice minutes.
- Promo codes **expire Jan 25, 2027, 5 pm PT**.

### 2d. Get (or keep) a phone number
- Console → **Phone Numbers → Manage → Buy a number**: **https://console.twilio.com/us1/develop/phone-numbers/manage/search**
- Pick a **Voice-capable** number. Trial gives you one; after upgrading you can keep/buy one.

### 2e. Find your Account SID and Auth Token (needed for `.env`)
- On the Console home/dashboard: **https://console.twilio.com** → "Account Info" panel shows **Account SID** and **Auth Token** (click to reveal). Copy both.

---

## 3. Put your 3 secrets into `.env`

In the project folder there is a file named `.env` (copied from `.env.example`).
Open it in any text editor and fill these in:

```
GEMINI_API_KEY=AIza...your key...
TWILIO_ACCOUNT_SID=AC...your sid...
TWILIO_AUTH_TOKEN=...your auth token...
TWILIO_PHONE_NUMBER=+1XXXXXXXXXX      # the number you got in step 2d
GEMINI_MODEL=gemini-2.5-flash
PUBLIC_HOST=                          # filled in step 4
BUSINESS_NAME=Bright Smile Dental
BUSINESS_TIMEZONE=America/New_York
```

- Never commit `.env` (it's already in `.gitignore`).
- `PUBLIC_HOST` you set in the next step.

Install the dependencies once:
```powershell
cd "C:\Users\Hp\OneDrive\Desktop\mano\unv\twilio-frontdesk-ai"
pip install -r requirements.txt
```

**Optional sanity check with no phone needed** (uses only your Gemini key):
```powershell
python -m scripts.seed      # adds a couple of demo bookings (incl. BSD-0001)
python -m scripts.chat      # talk to the receptionist in your terminal
```

---

## 4. Make the server reachable by Twilio

Twilio needs a public **HTTPS/WSS** address. Two routes:

### Route A — Local + Cloudflare tunnel (free, fastest, best for recording)
Free, no account, no card. Your laptop must stay on while you demo/record.

1. Install cloudflared (one time):
   ```powershell
   winget install --id Cloudflare.cloudflared
   ```
   (Or download `cloudflared.exe` from https://github.com/cloudflare/cloudflared/releases and put it on your PATH.)
2. Start the tunnel; it prints a public URL like `https://something.trycloudflare.com`:
   ```powershell
   cloudflared tunnel --url http://localhost:8080
   ```
3. Copy that host (without `https://`) into `PUBLIC_HOST` in `.env`, e.g.
   `PUBLIC_HOST=something.trycloudflare.com`
4. In a second terminal, start the server:
   ```powershell
   cd "C:\Users\Hp\OneDrive\Desktop\mano\unv\twilio-frontdesk-ai"
   uvicorn app.main:app --port 8080
   ```
   *(Tip: start the tunnel first to learn the URL, set PUBLIC_HOST, then start the server.)*

**ngrok alternative:** `ngrok http 8080` (needs a free ngrok account + authtoken), then use that host as `PUBLIC_HOST`.

### Route B — Cloud host (stays up for judging in February)
Judges may call during **Feb 4–16, 2027**, so for that window use a real host.
Free tiers may ask for a card.

- **Render** (`render.yaml` is in the repo): https://render.com → New + → Blueprint → pick the repo → set the env vars (`GEMINI_API_KEY`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`, `PUBLIC_HOST`=the onrender host).
- **Railway** (`Procfile` + `railway.json` in repo): https://railway.app → New Project → Deploy from GitHub → set the same variables → Settings → Networking → Generate Domain → use that as `PUBLIC_HOST`.
- **Fly.io**: `fly launch`, then `fly secrets set` the same variables.

Whichever host you use, `PUBLIC_HOST` must be that host's public domain.

---

## 5. Point your Twilio number at the app

1. Twilio Console → **Phone Numbers → Manage → Active numbers** → click your number.
2. Scroll to **Voice Configuration → "A call comes in"**.
3. Set it to **Webhook**, URL = `https://<YOUR_PUBLIC_HOST>/voice`, HTTP method **POST**.
4. **Save**.

---

## 6. Test the call

- If using a cloud host or a sleeping free tier, open `https://<PUBLIC_HOST>/` once in a browser to wake it (you should see `{"status":"ok",...}`).
- Call your Twilio number from your phone.
- The agent should greet you. Try: "Book a cleaning tomorrow afternoon," give a name, get a confirmation; then "Cancel BSD-0001."
- If something's off, see Troubleshooting below.

---

## 7. Record the demo video (under 3 minutes)

- Follow the word-for-word script in **`VIDEO_SCRIPT.md`** (in the repo).
- Put the call on **speakerphone** and screen-record (OBS, your phone's recorder, or Loom).
- Show a working call in the first 10–15 seconds (judges love this).
- Upload to **YouTube** set to **Public** (not Unlisted/Private). Copy the link.

---

## 8. Finish the Devpost submission

Open your draft: **https://devpost.com/submit-to/31893-twilio-voice-ai-hackathon/manage/submissions**
→ project **FrontDesk AI** → go through the steps. Already filled: name, tagline,
story, tech tags, Track 1, repo URL, tech-requirement explanation. Add the rest:

- **Project Media:** paste your **YouTube** link + upload a thumbnail image.
- **Additional info → "working demo / hosted URL":** your `https://<PUBLIC_HOST>` (or repo URL again if no separate site).
- **Additional info → phone number:** the Twilio number judges can dial.
- **Additional info → testing instructions:** e.g. "Call the number above. Try booking a cleaning, then cancel confirmation BSD-0001."
- **Tick the two eligibility checkboxes**, answer the **Affiliation declaration** (you are not affiliated with Twilio/Devpost), and the **skills survey**.
- Click **Submit** (you can keep editing until the deadline).

---

## 9. Troubleshooting

- **Call connects but agent is silent / errors:** check `PUBLIC_HOST` matches your live URL exactly (no `https://`, no trailing slash) and that the server was (re)started after you set it. Check server logs.
- **"Conversation Relay not available":** your Twilio account isn't upgraded yet — redeem the promo (step 2c).
- **Agent doesn't respond / Gemini error:** check `GEMINI_API_KEY` is valid and has quota (free tier has rate limits).
- **No SMS confirmation:** SMS needs valid `TWILIO_*` values; the call still works without it (it just logs "SMS skipped").
- **Free host sleeping:** open the URL once to wake it before calling.
- **Run the tests** to confirm the core logic is intact: `python -m pytest -q`

---

## 10. Costs & deadlines

- **Gemini:** free tier.
- **Twilio:** the $25 promo covers the upgrade + demo minutes; you're responsible for any usage beyond that (check Console → usage).
- **Hosting:** local+tunnel is free; cloud free tiers may ask for a card.
- **Deadlines:** promo request by **Jan 22**; promo expires **Jan 25, 5 pm PT**; **submission by Jan 25, 2027, 5 pm PT**; winners **Feb 19, 2027**.

---

Built by Manohar Kumar Sah for the Twilio Voice AI Hackathon 2026.
