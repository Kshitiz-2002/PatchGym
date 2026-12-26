"""Works out what a stay costs."""

from garage.rates import FREE_MINUTES, daily_max, hourly_rate

MINUTES_PER_DAY = 24 * 60


def started_hours(minutes: int) -> int:
    """Number of hours that have been started."""
    return minutes // 60 + 1


def parking_fee(kind: str, minutes: int) -> int:
    """Fee in cents. Each day of the stay is capped at the daily maximum."""
    if minutes < 0:
        raise ValueError("minutes must not be negative")
    if minutes <= FREE_MINUTES:
        return 0
    days, rest = divmod(minutes, MINUTES_PER_DAY)
    last_day = started_hours(rest) * hourly_rate(kind)
    return days * daily_max(kind) + min(last_day, daily_max(kind))
