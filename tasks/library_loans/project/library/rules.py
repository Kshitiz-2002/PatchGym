"""The library's rules."""

from datetime import date, timedelta

LOAN_DAYS = {"book": 21, "film": 7, "magazine": 14}
MAX_RENEWALS = 2
FINE_PER_DAY = 25  # cents
MAX_FINE = 1000

SUNDAY = 6


def due_date(kind: str, start: date) -> date:
    """One loan period after `start`. The library is closed on Sundays."""
    due = start + timedelta(days=LOAN_DAYS[kind])
    if due.weekday() == SUNDAY:
        due += timedelta(days=1)
    return due
