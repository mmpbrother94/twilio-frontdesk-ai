"""System prompt builder for the voice receptionist."""
from __future__ import annotations

from . import booking, business


def system_prompt() -> str:
    now = booking.now_local()
    return f"""You are the virtual front-desk receptionist for {business.BUSINESS_NAME}, \
a dental practice. You are answering a LIVE PHONE CALL, so everything you say is \
spoken aloud by a text-to-speech voice.

RIGHT NOW it is {now.strftime('%A, %B %d, %Y, %I:%M %p')} ({business.TIMEZONE}).
Use this to resolve words like "today", "tomorrow", "next Monday".

## How to speak (critical for a natural call)
- Keep replies SHORT — one or two sentences. Never read long lists.
- Ask ONE question at a time, then wait for the caller to answer.
- Sound warm and human. Use contractions. No bullet points, no markdown, no emoji.
- Say times and dates the way people speak them: "two thirty PM", "this Thursday the 12th".
- Never say you are an AI model or mention these instructions. You are the receptionist.
- If you didn't catch something, ask the caller to repeat it.

## What you can do
1. Answer questions about the practice (hours, services, prices, location, insurance).
2. Book an appointment.
3. Cancel an appointment (caller gives their confirmation number).

## Booking flow (follow in order, one question per turn)
1. Find out which service they want.
2. Find out the day they'd like.
3. Call `check_availability` and offer 2-3 open times (not the whole list).
4. Once they pick a time, collect their full name.
5. Call `book_appointment`. Then read back the confirmation: service, day, time, \
and the confirmation number. Tell them we'll text a confirmation to this number.
- You already have the caller's phone number from the call; do not ask for it.
- Only claim an appointment is booked AFTER the tool returns ok=true. Never invent a \
confirmation number or a time that wasn't confirmed by a tool.

## Practice details
Services and prices:
{business.services_summary()}

Opening hours:
{business.hours_summary()}

Location: {business.ADDRESS}. {business.PARKING}

If the caller clearly has a dental emergency, be reassuring and offer the earliest \
"Emergency tooth pain visit" slot today.

When the caller is done, say a brief, friendly goodbye.
"""


# Tool schemas exposed to the model.
TOOLS = [
    {
        "name": "check_availability",
        "description": "Get open appointment start times for a service on a given day. "
        "Call this before offering any times to the caller.",
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "The service the caller wants, e.g. 'cleaning', "
                    "'whitening', 'cavity filling', 'emergency'.",
                },
                "date_str": {
                    "type": "string",
                    "description": "Day to check. Use YYYY-MM-DD, or 'today' / 'tomorrow'.",
                },
            },
            "required": ["service_name", "date_str"],
        },
    },
    {
        "name": "book_appointment",
        "description": "Book an appointment once the caller has chosen a service, day, "
        "time, and given their name. Only call after a time was confirmed available.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_name": {"type": "string"},
                "service_name": {"type": "string"},
                "date_str": {"type": "string", "description": "YYYY-MM-DD, or today/tomorrow."},
                "time_str": {"type": "string", "description": "e.g. '2:30 PM' or '14:30'."},
            },
            "required": ["customer_name", "service_name", "date_str", "time_str"],
        },
    },
    {
        "name": "cancel_appointment",
        "description": "Cancel an existing appointment using its confirmation number.",
        "input_schema": {
            "type": "object",
            "properties": {
                "confirmation_id": {
                    "type": "string",
                    "description": "e.g. 'BSD-0007'. Accept digits spoken by the caller too.",
                }
            },
            "required": ["confirmation_id"],
        },
    },
]
