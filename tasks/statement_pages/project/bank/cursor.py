"""The marker that says where the next page starts. Apps treat it as opaque text."""

from datetime import date

from bank.ledger import Payment


def make_cursor(last: Payment) -> str:
    return last.day.isoformat()


def is_after_cursor(payment: Payment, cursor: str) -> bool:
    """Whether a payment comes later in the statement, which means it is older."""
    return payment.day < date.fromisoformat(cursor)
