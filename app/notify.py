"""Outbound SMS confirmation via Twilio (optional, degrades gracefully)."""
from __future__ import annotations

import os

from . import business


def send_confirmation_sms(to_phone: str, result: dict) -> bool:
    """Text the caller a booking confirmation.

    No-ops (and logs) if Twilio creds or the caller number are missing, so the
    voice flow never breaks just because SMS isn't configured.
    """
    sid = os.getenv("TWILIO_ACCOUNT_SID")
    token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_PHONE_NUMBER")

    if not (sid and token and from_number and to_phone):
        print("[notify] SMS skipped (missing Twilio creds or caller number)")
        return False

    body = (
        f"{business.BUSINESS_NAME}: Hi {result['customer_name']}, your "
        f"{result['service']} is booked for {result['weekday']}, {result['date']} "
        f"at {result['time']}. Confirmation {result['confirmation_id']}. "
        f"Reply to this text to reach us."
    )
    try:
        from twilio.rest import Client

        Client(sid, token).messages.create(to=to_phone, from_=from_number, body=body)
        print(f"[notify] Confirmation SMS sent to {to_phone}")
        return True
    except Exception as exc:  # pragma: no cover - network/credential dependent
        print(f"[notify] SMS failed: {exc}")
        return False
