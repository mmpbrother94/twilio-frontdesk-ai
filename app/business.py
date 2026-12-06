"""Business profile for the FrontDesk AI receptionist.

Everything the agent knows about the business lives here, so one file turns
this from a dental clinic into a salon, a clinic, a law office, etc.
Edit the values and the agent adapts automatically.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

BUSINESS_NAME = os.getenv("BUSINESS_NAME", "Bright Smile Dental")
TIMEZONE = os.getenv("BUSINESS_TIMEZONE", "America/New_York")


@dataclass(frozen=True)
class Service:
    name: str
    duration_min: int
    price_usd: int


# Services offered. duration_min drives how appointment slots are generated.
SERVICES: list[Service] = [
    Service("Routine check-up & cleaning", 30, 90),
    Service("Teeth whitening", 60, 250),
    Service("Cavity filling", 45, 180),
    Service("Emergency tooth pain visit", 30, 120),
]

# Opening hours per weekday (24h local time). None = closed that day.
# Monday = 0 ... Sunday = 6 (matches Python's date.weekday()).
HOURS: dict[int, tuple[str, str] | None] = {
    0: ("09:00", "17:00"),  # Monday
    1: ("09:00", "17:00"),  # Tuesday
    2: ("09:00", "17:00"),  # Wednesday
    3: ("09:00", "19:00"),  # Thursday (late night)
    4: ("09:00", "17:00"),  # Friday
    5: ("10:00", "14:00"),  # Saturday
    6: None,                # Sunday (closed)
}

ADDRESS = "214 Maple Avenue, Suite 3, Springfield"
PARKING = "Free parking is available in the lot behind the building."

# Short FAQ the agent can answer directly without a tool call.
FAQ: dict[str, str] = {
    "insurance": "We accept most major dental insurance plans, including Delta "
    "Dental, Cigna, and Aetna. Bring your insurance card to your visit.",
    "new patients": "Yes, we're happily accepting new patients.",
    "payment": "We accept cash, all major cards, and offer interest-free "
    "payment plans for treatments over 500 dollars.",
    "emergency": "For a dental emergency we keep same-day slots open. I can "
    "book the earliest one for you right now.",
}


def weekday_name(weekday: int) -> str:
    return [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ][weekday]


def services_summary() -> str:
    """One-line-per-service summary used in the system prompt."""
    lines = []
    for s in SERVICES:
        lines.append(f"- {s.name}: {s.duration_min} min, ${s.price_usd}")
    return "\n".join(lines)


def hours_summary() -> str:
    lines = []
    for wd in range(7):
        h = HOURS[wd]
        label = weekday_name(wd)
        if h is None:
            lines.append(f"- {label}: closed")
        else:
            lines.append(f"- {label}: {h[0]} to {h[1]}")
    return "\n".join(lines)


def find_service(query: str) -> Service | None:
    """Loose match a spoken service name to a configured Service."""
    q = query.lower().strip()
    for s in SERVICES:
        if q in s.name.lower() or s.name.lower() in q:
            return s
    # keyword fallbacks
    keywords = {
        "clean": "Routine check-up & cleaning",
        "check": "Routine check-up & cleaning",
        "whiten": "Teeth whitening",
        "fill": "Cavity filling",
        "cavity": "Cavity filling",
        "pain": "Emergency tooth pain visit",
        "emergency": "Emergency tooth pain visit",
    }
    for kw, name in keywords.items():
        if kw in q:
            return next((s for s in SERVICES if s.name == name), None)
    return None
