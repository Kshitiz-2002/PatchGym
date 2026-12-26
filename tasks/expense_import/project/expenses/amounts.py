"""Amounts of money, kept as whole cents."""

import re

_AMOUNT = re.compile(r"\(?\$?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{2}))?\)?")


def parse_amount(text: str) -> int:
    """Read an amount as banks write it: `12.50`, `$1,200.00` or `(12.50)`."""
    match = _AMOUNT.fullmatch(text.strip())
    if match is None:
        raise ValueError(f"not an amount: {text!r}")
    whole, cents = match.groups()
    return int(whole.replace(",", "")) * 100 + int(cents or 0)


def format_amount(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100:,}.{abs(cents) % 100:02d}"
