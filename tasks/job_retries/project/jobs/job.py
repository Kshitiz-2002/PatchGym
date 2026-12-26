"""A job and its state."""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum


class Status(Enum):
    WAITING = "waiting"
    DONE = "done"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Job:
    name: str
    action: Callable[[], None]
    needs: list[str] = field(default_factory=list)
    max_attempts: int = 1
    status: Status = Status.WAITING
    attempts: int = 0
    retry_at: float = 0.0
