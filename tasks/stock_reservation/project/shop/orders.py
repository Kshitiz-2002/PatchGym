"""Orders and their life: placed, then shipped or cancelled."""

from dataclasses import dataclass


@dataclass
class Order:
    number: int
    lines: list[tuple[str, int]]
    status: str = "placed"
