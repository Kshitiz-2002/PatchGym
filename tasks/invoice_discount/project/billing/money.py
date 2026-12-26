"""Whole cents only. Halves are rounded up."""


def divide(numerator: int, denominator: int) -> int:
    """numerator / denominator, rounded to the nearest whole number."""
    return (2 * numerator + denominator) // (2 * denominator)


def percent_of(cents: int, percent: int) -> int:
    return divide(cents * percent, 100)


def show(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"
