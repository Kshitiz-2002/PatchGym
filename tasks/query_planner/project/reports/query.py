"""Describes a report. Column names are written as `table.column`."""

from dataclasses import dataclass, replace
from typing import Any


@dataclass(frozen=True)
class Condition:
    column: str
    operator: str
    value: Any

    @property
    def table(self) -> str:
        return self.column.split(".")[0]


@dataclass(frozen=True)
class Join:
    table: str
    left_column: str
    right_column: str
    keep_unmatched: bool


@dataclass(frozen=True)
class Query:
    table: str
    joined: Join | None = None
    conditions: tuple[Condition, ...] = ()

    def join(self, table: str, left_column: str, right_column: str) -> "Query":
        """Only rows with a partner in the other table."""
        return replace(self, joined=Join(table, left_column, right_column, False))

    def left_join(self, table: str, left_column: str, right_column: str) -> "Query":
        """All rows of the first table. Without a partner, the other columns are None."""
        return replace(self, joined=Join(table, left_column, right_column, True))

    def where(self, column: str, operator: str, value: Any) -> "Query":
        """Keep only the rows of the result that meet the condition."""
        condition = Condition(column, operator, value)
        return replace(self, conditions=(*self.conditions, condition))
