"""The sheet: set cells, read their values."""

import re

from sheet.errors import SheetError
from sheet.formula import Formula
from sheet.graph import Graph


class Sheet:
    def __init__(self) -> None:
        self._formulas: dict[str, Formula] = {}
        self._values: dict[str, float] = {}
        self._graph = Graph()

    def set(self, cell: str, content: str | float) -> None:
        """Store a number, or a formula that starts with `=`."""
        if not re.fullmatch(r"[A-Z]\d+", cell):
            raise SheetError(f"not a cell: {cell!r}")
        if isinstance(content, str) and content.startswith("="):
            formula = Formula(content[1:])
            self._graph.set_uses(cell, formula.uses)
            self._formulas[cell] = formula
            self._values[cell] = formula.calculate(self.get)
        else:
            self._graph.set_uses(cell, set())
            self._formulas.pop(cell, None)
            self._values[cell] = float(content)
        for name in self._graph.affected_by(cell):
            self._values[name] = self._formulas[name].calculate(self.get)

    def get(self, cell: str) -> float:
        """The value of a cell. Empty cells count as 0."""
        return self._values.get(cell, 0.0)
