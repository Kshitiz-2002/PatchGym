"""Connects addresses with pages."""

from web.router import Page, Router


class App:
    def __init__(self) -> None:
        self._router = Router()

    def route(self, pattern: str, method: str = "GET"):
        def register(page: Page) -> Page:
            self._router.add(method, pattern, page)
            return page

        return register

    def handle(self, method: str, path: str) -> tuple[int, str]:
        found = self._router.find(method, path.partition("?")[0])
        if found is None:
            return 404, "page not found"
        page, values = found
        return 200, page(**values)
