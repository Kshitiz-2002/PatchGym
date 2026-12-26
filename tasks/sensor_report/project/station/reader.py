"""Reads lines such as `07:30,12.5` from the station's log."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    time: str
    celsius: float | None  # None when the sensor gave no value


def parse_line(line: str) -> Reading:
    time, _, value = line.strip().partition(",")
    if len(time) != 5 or time[2] != ":":
        raise ValueError(f"bad line: {line!r}")
    return Reading(time, float(value) if value.strip() else None)


def parse_log(text: str) -> list[Reading]:
    return [parse_line(line) for line in text.splitlines() if line.strip()]
