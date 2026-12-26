"""Decides when each condition is checked.

Checking a condition while a table is read keeps the join small and fast.
"""

from dataclasses import dataclass, field

from reports.query import Condition, Query


@dataclass
class Plan:
    while_reading: dict[str, list[Condition]] = field(default_factory=dict)
    after_join: list[Condition] = field(default_factory=list)


def make_plan(query: Query) -> Plan:
    plan = Plan()
    readable = {query.table}
    if query.joined:
        readable.add(query.joined.table)
    for condition in query.conditions:
        if condition.table in readable:
            plan.while_reading.setdefault(condition.table, []).append(condition)
        else:
            plan.after_join.append(condition)
    return plan
