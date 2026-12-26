"""Runs a report on tables, which are lists of dictionaries."""

from typing import Any

from reports.conditions import Row, all_hold
from reports.planner import Plan, make_plan
from reports.query import Join, Query

Tables = dict[str, list[dict[str, Any]]]


def run(query: Query, tables: Tables) -> list[Row]:
    plan = make_plan(query)
    rows = _read(query.table, tables, plan)
    if query.joined:
        right = _read(query.joined.table, tables, plan)
        rows = _join(rows, right, query.table, query.joined, tables)
    return [row for row in rows if all_hold(plan.after_join, row)]


def _read(table: str, tables: Tables, plan: Plan) -> list[Row]:
    rows = [{f"{table}.{name}": value for name, value in row.items()} for row in tables[table]]
    conditions = plan.while_reading.get(table, [])
    return [row for row in rows if all_hold(conditions, row)]


def _join(left: list[Row], right: list[Row], table: str, join: Join, tables: Tables) -> list[Row]:
    partners: dict[Any, list[Row]] = {}
    for row in right:
        partners.setdefault(row[f"{join.table}.{join.right_column}"], []).append(row)

    columns = {name for row in tables[join.table] for name in row}
    empty = {f"{join.table}.{name}": None for name in sorted(columns)}
    result = []
    for row in left:
        found = partners.get(row[f"{table}.{join.left_column}"], [])
        if not found and join.keep_unmatched:
            found = [empty]
        result += [{**row, **partner} for partner in found]
    return result
