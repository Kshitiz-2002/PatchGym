"""Statistics over one day of readings."""

from dataclasses import dataclass

from station.reader import Reading


@dataclass(frozen=True)
class Summary:
    count: int
    average: float
    lowest: float
    highest: float


def usable_values(readings: list[Reading]) -> list[float]:
    """The values of all readings where the sensor worked."""
    return [reading.celsius for reading in readings if reading.celsius]


def summarize(readings: list[Reading]) -> Summary | None:
    """None if there is no usable reading at all."""
    values = usable_values(readings)
    if not values:
        return None
    return Summary(
        count=len(values),
        average=sum(values) / len(values),
        lowest=min(values),
        highest=max(values),
    )
