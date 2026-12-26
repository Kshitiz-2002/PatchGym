from dataclasses import dataclass
from typing import Any


@dataclass
class Entry:
    value: Any
    expires_at: float

    def expired(self, now: float) -> bool:
        return now >= self.expires_at
