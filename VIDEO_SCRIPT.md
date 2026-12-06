# Demo video script (under 3 minutes)

Twilio's judges want to see a live call working in the first 10-15 seconds. Keep
it tight. Record your screen plus the phone's speaker (put the call on
speakerphone). Total target: ~2 minutes 30 seconds.

Before you hit record:
- Open your deployed URL once so the server is awake (free hosts sleep).
- Run `python -m scripts.seed` so there's a booking to cancel (BSD-0001).
- Have your Twilio number saved in your phone.
- Put the phone on speaker so the agent's voice is captured.

---

## Scene 1 - Live call + booking (0:00 - 1:10)

Dial the number. As it connects, say on camera:
> "This is FrontDesk AI. I'm calling the number as if I'm a customer."

Agent greets you. Then speak these lines, pausing for its replies:

- You: "Hi, I'd like to book a teeth cleaning."
- You: "Do you have anything tomorrow afternoon?"
- (Agent offers times) You: "Let's do 2 PM."
- (Agent asks your name) You: "Manohar."
- Agent confirms the booking and reads back the confirmation number.

Then hold up / show the **SMS confirmation** that arrives on the phone.

## Scene 2 - Ask a question + interrupt (1:10 - 1:40)

- You: "Quick question, do you take Delta Dental insurance?"
- While it's answering, **talk over it**: "Actually, what are your Saturday hours?"
  (This shows real-time barge-in: it stops and answers the new question.)

## Scene 3 - Cancel (1:40 - 2:05)

- You: "I need to cancel an appointment. My confirmation is B S D 0 0 0 1."
- Agent confirms the cancellation.

## Scene 4 - 10-second architecture (2:05 - 2:25)

Show this line on screen (a slide or the README diagram) and read it:
> "The call goes from Twilio Conversation Relay to my FastAPI server over a
> WebSocket, to Claude with booking tools, backed by a database and Twilio SMS."

## Scene 5 - Closing line (2:25 - 2:30)

> "Every missed call is missed revenue. FrontDesk AI answers them, 24/7, for the
> price of a phone number."

---

Tips
- Write the confirmation number down when you hear it in Scene 1 if you want to
  cancel that exact one instead of the seeded BSD-0001.
- If a reply is slow, cut the dead air in editing; judges stop at 3:00.
- Upload to YouTube as Public (not Unlisted/Private) and paste the link into the
  Devpost "Project Media" step.
