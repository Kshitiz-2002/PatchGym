"""Remembers the complete rights of a role, since they are needed for every request."""

from collections.abc import Callable


class RightsCache:
    def __init__(self, load: Callable[[str], frozenset[str]]) -> None:
        self._load = load
        self._known: dict[str, frozenset[str]] = {}
        self.loads = 0  # shown on the monitoring page

    def rights(self, role: str) -> frozenset[str]:
        if role not in self._known:
            self.loads += 1
            self._known[role] = self._load(role)
        return self._known[role]

    def forget(self, role: str) -> None:
        self._known.pop(role, None)
