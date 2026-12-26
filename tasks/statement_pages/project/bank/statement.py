"""The account statement, page by page."""

from dataclasses import dataclass

from bank.cursor import is_after_cursor, make_cursor
from bank.ledger import Ledger, Payment


@dataclass(frozen=True)
class Page:
    payments: list[Payment]
    next_cursor: str | None  # None on the last page


def statement_page(ledger: Ledger, size: int, cursor: str | None = None) -> Page:
    """Up to `size` payments, newest first, starting after the cursor."""
    if size < 1:
        raise ValueError("size must be at least 1")
    remaining = [
        payment
        for payment in ledger.newest_first()
        if cursor is None or is_after_cursor(payment, cursor)
    ]
    shown = remaining[:size]
    more = len(remaining) > size
    return Page(shown, make_cursor(shown[-1]) if more else None)
