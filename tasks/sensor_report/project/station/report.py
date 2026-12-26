"""The text of the daily report."""

from station.reader import parse_log
from station.stats import summarize


def daily_report(day: str, log: str) -> str:
    summary = summarize(parse_log(log))
    if summary is None:
        return f"{day}: no data"
    return (
        f"{day}: average {summary.average:.1f}, "
        f"from {summary.lowest:.1f} to {summary.highest:.1f} "
        f"({summary.count} readings)"
    )
