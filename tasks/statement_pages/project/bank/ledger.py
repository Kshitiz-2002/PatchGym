"""All payments of one account."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Payment:
    number: int  # counts up, unique within the account
    day: date
    cents: int
    text: str


class Ledger:
    def __init__(self) -> None:
        self._payments: list[Payment] = []

    def book(self, day: date, cents: int, text: str) -> Payment:
        """Payments may be booked for a day in the past."""
        payment = Payment(len(self._payments) + 1, day, cents, text)
        self._payments.append(payment)
        return payment

    def balance(self) -> int:
        return sum(payment.cents for payment in self._payments)

    def newest_first(self) -> list[Payment]:
        return sorted(
            self._payments, key=lambda payment: (payment.day, payment.number), reverse=True
        )
