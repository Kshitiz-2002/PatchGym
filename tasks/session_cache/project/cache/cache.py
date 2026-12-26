"""A cache with a maximum size and a lifetime for each entry."""

from collections import OrderedDict
from collections.abc import Callable
from typing import Any

from cache.entry import Entry
from cache.stats import Stats


class SessionCache:
    def __init__(self, max_size: int, lifetime: float, clock: Callable[[], float]) -> None:
        if max_size < 1:
            raise ValueError("max_size must be at least 1")
        self._max_size = max_size
        self._lifetime = lifetime
        self._clock = clock
        # The entry that was not used for the longest time comes first.
        self._entries: OrderedDict[str, Entry] = OrderedDict()
        self.stats = Stats()

    def get(self, key: str) -> Any:
        """The value, or None if there is none or it has expired."""
        entry = self._entries.get(key)
        if entry is None or entry.expired(self._clock()):
            self.stats.misses += 1
            return None
        self._entries.move_to_end(key)
        self.stats.hits += 1
        return entry.value

    def set(self, key: str, value: Any, lifetime: float | None = None) -> None:
        now = self._clock()
        duration = self._lifetime if lifetime is None else lifetime
        if key not in self._entries:
            self._make_room()
        self._entries[key] = Entry(value, now + duration)
        self._entries.move_to_end(key)

    def delete(self, key: str) -> None:
        self._entries.pop(key, None)

    def __len__(self) -> int:
        """Number of entries that can still be used."""
        now = self._clock()
        return sum(not entry.expired(now) for entry in self._entries.values())

    def _make_room(self) -> None:
        while len(self._entries) >= self._max_size:
            self._entries.popitem(last=False)
            self.stats.evicted += 1
