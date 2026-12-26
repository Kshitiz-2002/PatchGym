"""The event that is handed to every handler."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Event:
    topic: str
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.topic or self.topic != self.topic.strip():
            raise ValueError("topic must not be empty or padded with spaces")
