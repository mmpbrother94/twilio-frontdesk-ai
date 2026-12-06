"""Seed a couple of bookings so the demo has realistic availability and a
cancellable confirmation number (BSD-0001).

    python -m scripts.seed
"""
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

from app import booking  # noqa: E402


def main() -> None:
    booking.init_db()
    day = booking.now_local().date() + timedelta(days=1)
    # Walk to the next day the practice is open.
    while booking.business.HOURS[day.weekday()] is None:
        day += timedelta(days=1)
    iso = day.isoformat()

    r1 = booking.book_appointment("Existing Patient", "+15557770001", "cleaning", iso, "9:00 AM")
    r2 = booking.book_appointment("Existing Patient", "+15557770002", "whitening", iso, "11:00 AM")
    for r in (r1, r2):
        status = r.get("confirmation_id", r.get("reason"))
        print("seeded:", status, "-", r.get("time"), "on", iso)


if __name__ == "__main__":
    main()
