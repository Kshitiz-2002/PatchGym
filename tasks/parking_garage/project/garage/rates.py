"""Price list. All amounts are in cents."""

FREE_MINUTES = 10

HOURLY = {"car": 300, "van": 450, "motorbike": 150}
DAILY_MAX = {"car": 2400, "van": 3600, "motorbike": 1000}


def hourly_rate(kind: str) -> int:
    if kind not in HOURLY:
        raise ValueError(f"unknown vehicle kind: {kind}")
    return HOURLY[kind]


def daily_max(kind: str) -> int:
    if kind not in DAILY_MAX:
        raise ValueError(f"unknown vehicle kind: {kind}")
    return DAILY_MAX[kind]
