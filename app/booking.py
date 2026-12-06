"""SQLite-backed appointment store and availability logic.

Deliberately dependency-free (stdlib sqlite3) so judges can run it instantly.
In production you'd swap this module for a real scheduling system / EHR.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from . import business

DB_PATH = os.getenv("FRONTDESK_DB", "frontdesk.db")
SLOT_STEP_MIN = 30  # slots are offered on a 30-minute grid


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone         TEXT,
                service       TEXT NOT NULL,
                start_iso     TEXT NOT NULL,
                duration_min  INTEGER NOT NULL,
                status        TEXT NOT NULL DEFAULT 'booked',
                created_iso   TEXT NOT NULL
            )
            """
        )


def tz() -> ZoneInfo:
    return ZoneInfo(business.TIMEZONE)


def now_local() -> datetime:
    return datetime.now(tz())


def _parse_date(value: str) -> date:
    """Accept YYYY-MM-DD, or the words today / tomorrow."""
    v = value.strip().lower()
    today = now_local().date()
    if v in ("today",):
        return today
    if v in ("tomorrow", "tmrw"):
        return today + timedelta(days=1)
    return date.fromisoformat(value.strip())


def _booked_starts(day: date) -> set[str]:
    """HH:MM strings already taken on that day (status booked)."""
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)
    with _conn() as c:
        rows = c.execute(
            "SELECT start_iso FROM appointments "
            "WHERE status='booked' AND start_iso >= ? AND start_iso < ?",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    out = set()
    for r in rows:
        out.add(datetime.fromisoformat(r["start_iso"]).strftime("%H:%M"))
    return out


def get_available_slots(date_str: str, service_name: str) -> dict:
    """Return open start times for a service on a given day.

    Returns a dict the agent can read back to the caller.
    """
    svc = business.find_service(service_name)
    if svc is None:
        return {
            "ok": False,
            "reason": f"I don't offer '{service_name}'. I can do: "
            + ", ".join(s.name for s in business.SERVICES),
        }
    try:
        day = _parse_date(date_str)
    except ValueError:
        return {"ok": False, "reason": "I couldn't understand that date."}

    if day < now_local().date():
        return {"ok": False, "reason": "That date is in the past."}

    hours = business.HOURS[day.weekday()]
    if hours is None:
        return {
            "ok": False,
            "reason": f"We're closed on {business.weekday_name(day.weekday())}s.",
        }

    open_h, close_h = (datetime.strptime(h, "%H:%M").time() for h in hours)
    taken = _booked_starts(day)

    slots: list[str] = []
    cursor = datetime.combine(day, open_h)
    last_start = datetime.combine(day, close_h) - timedelta(minutes=svc.duration_min)
    min_start = now_local() + timedelta(hours=1)  # no slots within the next hour

    while cursor <= last_start:
        hhmm = cursor.strftime("%H:%M")
        aware = cursor.replace(tzinfo=tz())
        if hhmm not in taken and aware >= min_start:
            slots.append(cursor.strftime("%I:%M %p").lstrip("0"))
        cursor += timedelta(minutes=SLOT_STEP_MIN)

    return {
        "ok": True,
        "service": svc.name,
        "date": day.isoformat(),
        "weekday": business.weekday_name(day.weekday()),
        "duration_min": svc.duration_min,
        "price_usd": svc.price_usd,
        "available": slots,
    }


def book_appointment(
    customer_name: str, phone: str, service_name: str, date_str: str, time_str: str
) -> dict:
    svc = business.find_service(service_name)
    if svc is None:
        return {"ok": False, "reason": f"Unknown service '{service_name}'."}
    try:
        day = _parse_date(date_str)
    except ValueError:
        return {"ok": False, "reason": "I couldn't understand that date."}

    # Accept "2:30 PM", "14:30", "2 pm"
    parsed = None
    for fmt in ("%I:%M %p", "%I %p", "%H:%M"):
        try:
            parsed = datetime.strptime(time_str.strip().upper(), fmt).time()
            break
        except ValueError:
            continue
    if parsed is None:
        return {"ok": False, "reason": f"I couldn't understand the time '{time_str}'."}

    start_dt = datetime.combine(day, parsed)

    if start_dt.strftime("%H:%M") in _booked_starts(day):
        return {"ok": False, "reason": "Sorry, that slot was just taken."}

    created = now_local().isoformat()
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO appointments "
            "(customer_name, phone, service, start_iso, duration_min, status, created_iso) "
            "VALUES (?,?,?,?,?,'booked',?)",
            (customer_name, phone, svc.name, start_dt.isoformat(), svc.duration_min, created),
        )
        appt_id = cur.lastrowid

    return {
        "ok": True,
        "confirmation_id": f"BSD-{appt_id:04d}",
        "customer_name": customer_name,
        "service": svc.name,
        "date": day.isoformat(),
        "weekday": business.weekday_name(day.weekday()),
        "time": start_dt.strftime("%I:%M %p").lstrip("0"),
        "price_usd": svc.price_usd,
    }


def cancel_appointment(confirmation_id: str) -> dict:
    try:
        appt_id = int(confirmation_id.split("-")[-1])
    except (ValueError, IndexError):
        return {"ok": False, "reason": "That confirmation number doesn't look right."}
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM appointments WHERE id=? AND status='booked'", (appt_id,)
        ).fetchone()
        if row is None:
            return {"ok": False, "reason": "I couldn't find an active booking with that number."}
        c.execute("UPDATE appointments SET status='cancelled' WHERE id=?", (appt_id,))
    return {"ok": True, "confirmation_id": confirmation_id, "service": row["service"]}
