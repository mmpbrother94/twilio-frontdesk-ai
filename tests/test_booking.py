"""Unit tests for the booking engine (no network, no Twilio, no Claude)."""
import os
import tempfile
from datetime import date, timedelta

# Point the store at a throwaway DB before importing the module.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["FRONTDESK_DB"] = _tmp.name

from app import booking  # noqa: E402


def _next_weekday(target: int) -> str:
    """ISO date string for the next upcoming given weekday (Mon=0)."""
    d = booking.now_local().date() + timedelta(days=1)
    while d.weekday() != target:
        d += timedelta(days=1)
    return d.isoformat()


def setup_function() -> None:
    # Fresh schema for each test.
    with booking._conn() as c:
        c.execute("DROP TABLE IF EXISTS appointments")
    booking.init_db()


def test_availability_open_on_monday():
    res = booking.get_available_slots(_next_weekday(0), "cleaning")
    assert res["ok"] is True
    assert len(res["available"]) > 0
    assert res["service"] == "Routine check-up & cleaning"


def test_closed_on_sunday():
    res = booking.get_available_slots(_next_weekday(6), "cleaning")
    assert res["ok"] is False
    assert "closed" in res["reason"].lower()


def test_book_then_slot_unavailable():
    day = _next_weekday(1)  # Tuesday, open 09:00-17:00
    before = booking.get_available_slots(day, "cleaning")["available"]
    chosen = before[2]  # pick a slot not blocked by the 1-hour lead time

    booked = booking.book_appointment("Asha Rao", "+15551112222", "cleaning", day, chosen)
    assert booked["ok"] is True
    assert booked["confirmation_id"].startswith("BSD-")

    after = booking.get_available_slots(day, "cleaning")["available"]
    assert chosen not in after


def test_cancel_frees_record():
    day = _next_weekday(2)  # Wednesday
    slots = booking.get_available_slots(day, "whitening")["available"]
    booked = booking.book_appointment("Dev Patel", "+15553334444", "whitening", day, slots[1])
    cid = booked["confirmation_id"]

    cancelled = booking.cancel_appointment(cid)
    assert cancelled["ok"] is True

    # Cancelling an unknown id fails gracefully.
    assert booking.cancel_appointment("BSD-9999")["ok"] is False


def test_unknown_service():
    res = booking.get_available_slots(_next_weekday(0), "haircut")
    assert res["ok"] is False
