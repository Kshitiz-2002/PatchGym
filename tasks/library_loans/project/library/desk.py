"""What members can do at the desk: borrow, renew and return."""

from datetime import date

from library.loan import Loan
from library.rules import FINE_PER_DAY, MAX_FINE, MAX_RENEWALS, due_date


class LoanError(Exception):
    """The request breaks a rule of the library."""


class Desk:
    def __init__(self) -> None:
        self._loans: dict[str, Loan] = {}

    def borrow(self, member: str, title: str, kind: str, today: date) -> Loan:
        if title in self._loans:
            raise LoanError(f"{title} is already on loan")
        loan = Loan(title, kind, member, due_date(kind, today))
        self._loans[title] = loan
        return loan

    def renew(self, title: str, today: date) -> date:
        """Extend a loan and return the new due date."""
        loan = self._find(title)
        if loan.overdue(today):
            raise LoanError(f"{title} is overdue")
        if loan.renewals >= MAX_RENEWALS:
            raise LoanError(f"{title} cannot be renewed again")
        loan.renewals += 1
        loan.due = due_date(loan.kind, today)
        return loan.due

    def give_back(self, title: str, today: date) -> int:
        """End a loan and return the fine in cents."""
        loan = self._find(title)
        del self._loans[title]
        days_late = max(0, (today - loan.due).days)
        return min(days_late * FINE_PER_DAY, MAX_FINE)

    def _find(self, title: str) -> Loan:
        if title not in self._loans:
            raise LoanError(f"{title} is not on loan")
        return self._loans[title]
