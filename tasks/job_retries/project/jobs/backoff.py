"""How long to wait before trying again."""

FIRST_DELAY = 10.0
MAX_DELAY = 300.0


def delay_after(attempts: int) -> float:
    """10 seconds after the first attempt, then twice as long each time."""
    return min(FIRST_DELAY * 2 ** (attempts - 1), MAX_DELAY)
