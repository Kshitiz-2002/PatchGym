"""Reads and calculates formulas: numbers, cells, + - *, brackets and SUM(A1:A9)."""

import re
from collections.abc import Callable

from sheet.errors import SheetError

_TOKEN = re.compile(r"\s*(?:(SUM\([A-Z]\d+:[A-Z]\d+\))|([A-Z]\d+)|(\d+(?:\.\d+)?)|([-+*()]))")


def tokenize(text: str) -> list[str]:
    tokens, position = [], 0
    text = text.rstrip()
    while position < len(text):
        match = _TOKEN.match(text, position)
        if match is None:
            raise SheetError(f"cannot read {text[position:]!r}")
        tokens.append(match[0].strip())
        position = match.end()
    return tokens


def cells_in(token: str) -> list[str]:
    """The cells a token refers to. Ranges stay within one column."""
    if token.startswith("SUM("):
        first, last = token[4:-1].split(":")
        if first[0] != last[0]:
            raise SheetError("a range must stay within one column")
        return [f"{first[0]}{row}" for row in range(int(first[1:]), int(last[1:]) + 1)]
    return [token] if token[0].isalpha() else []


class Formula:
    def __init__(self, text: str) -> None:
        self.tokens = tokenize(text)
        self.uses = {cell for token in self.tokens for cell in cells_in(token)}
        self.calculate(lambda cell: 0)  # reports syntax errors right away

    def calculate(self, value_of: Callable[[str], float]) -> float:
        self._rest = list(self.tokens)
        self._value_of = value_of
        result = self._sum()
        if self._rest:
            raise SheetError(f"unexpected {self._rest[0]!r}")
        return result

    def _sum(self) -> float:
        result = self._product()
        while self._rest and self._rest[0] in "+-":
            sign = 1 if self._rest.pop(0) == "+" else -1
            result += sign * self._product()
        return result

    def _product(self) -> float:
        result = self._atom()
        while self._rest and self._rest[0] == "*":
            self._rest.pop(0)
            result *= self._atom()
        return result

    def _atom(self) -> float:
        if not self._rest:
            raise SheetError("the formula is not complete")
        token = self._rest.pop(0)
        if token == "(":
            result = self._sum()
            if not self._rest or self._rest.pop(0) != ")":
                raise SheetError("a bracket is not closed")
            return result
        if token in "+-*)":
            raise SheetError(f"unexpected {token!r}")
        if cells := cells_in(token):
            return sum(self._value_of(cell) for cell in cells)
        return float(token)
