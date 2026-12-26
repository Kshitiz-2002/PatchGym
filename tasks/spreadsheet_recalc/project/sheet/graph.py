"""Knows which cells use which other cells."""

from sheet.errors import SheetError


class Graph:
    def __init__(self) -> None:
        self._uses: dict[str, set[str]] = {}

    def set_uses(self, cell: str, uses: set[str]) -> None:
        """Replace what `cell` uses. Refuses circles."""
        if cell in uses or any(name in uses for name in self.affected_by(cell)):
            raise SheetError(f"{cell} would depend on itself")
        self._uses[cell] = set(uses)

    def used_by(self, cell: str) -> list[str]:
        """Cells whose formula mentions `cell`."""
        return sorted(name for name, uses in self._uses.items() if cell in uses)

    def affected_by(self, cell: str) -> list[str]:
        """All cells to calculate again after `cell` has changed, directly or indirectly."""
        found: list[str] = []
        waiting = self.used_by(cell)
        while waiting:
            name = waiting.pop(0)
            if name not in found:
                found.append(name)
                waiting += self.used_by(name)
        return found
