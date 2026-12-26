"""Reads the bank's CSV export: date, category, amount."""

import csv
import io
from dataclasses import dataclass

from expenses.amounts import parse_amount


@dataclass(frozen=True)
class Expense:
    date: str
    category: str
    cents: int


def read_csv(text: str) -> list[Expense]:
    rows = csv.DictReader(io.StringIO(text))
    return [
        Expense(row["date"], row["category"].strip().lower(), parse_amount(row["amount"]))
        for row in rows
    ]
