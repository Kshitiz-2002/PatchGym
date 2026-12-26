"""The note, and the rule for which of two versions wins."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    id: str
    text: str
    updated_at: int
    deleted: bool = False


def is_newer(candidate: Note, current: Note | None) -> bool:
    return current is None or candidate.updated_at > current.updated_at
