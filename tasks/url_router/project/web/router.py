"""Finds the page for an address.

Fixed parts of an address go before placeholders, whatever the order of registration. The
parts are compared from left to right.
"""

from collections.abc import Callable
from dataclasses import dataclass

from web.pattern import Pattern

Page = Callable[..., str]


@dataclass(frozen=True)
class Route:
    method: str
    pattern: Pattern
    page: Page


class Router:
    def __init__(self) -> None:
        self._routes: list[Route] = []

    def add(self, method: str, pattern: str, page: Page) -> None:
        self._routes.append(Route(method.upper(), Pattern(pattern), page))
        self._routes.sort(key=lambda route: route.pattern.rank())

    def find(self, method: str, path: str) -> tuple[Page, dict[str, str]] | None:
        for route in self._routes:
            values = route.pattern.match(path)
            if values is not None and route.method == method.upper():
                return route.page, values
        return None
