"""Totals per category."""

from expenses.amounts import format_amount
from expenses.importer import Expense


def totals(expenses: list[Expense]) -> dict[str, int]:
    result: dict[str, int] = {}
    for expense in expenses:
        result[expense.category] = result.get(expense.category, 0) + expense.cents
    return result


def report(expenses: list[Expense]) -> str:
    """One line per category, the largest total first."""
    ordered = sorted(totals(expenses).items(), key=lambda item: (-item[1], item[0]))
    return "\n".join(f"{category}: {format_amount(cents)}" for category, cents in ordered)
