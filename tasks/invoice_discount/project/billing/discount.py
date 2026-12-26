"""Spreads a discount over the lines of an invoice."""

from billing.money import divide


def spread(cents: int, weights: list[int]) -> list[int]:
    """Split `cents` into one part per weight, in proportion to the weights."""
    total = sum(weights)
    if total == 0:
        return [0] * len(weights)
    return [divide(cents * weight, total) for weight in weights]
