"""Checks conditions. As in SQL, comparing with a missing value is never true."""

from typing import Any

from reports.query import Condition

Row = dict[str, Any]

_COMPARE = {
    "=": lambda a, b: a == b,
    "<": lambda a, b: a < b,
    ">": lambda a, b: a > b,
}


def holds(condition: Condition, row: Row) -> bool:
    if condition.column not in row:
        raise KeyError(f"unknown column: {condition.column}")
    value = row[condition.column]
    if condition.operator == "is":
        return value is condition.value
    if condition.operator not in _COMPARE:
        raise ValueError(f"unknown operator: {condition.operator}")
    if value is None or condition.value is None:
        return False
    return _COMPARE[condition.operator](value, condition.value)


def all_hold(conditions: list[Condition], row: Row) -> bool:
    return all(holds(condition, row) for condition in conditions)
