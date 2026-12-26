"""Looks up the names used in a template."""

from typing import Any

from mailer.errors import TemplateError


class Context:
    def __init__(self, values: dict[str, Any]) -> None:
        self._values = dict(values)

    def set(self, name: str, value: Any) -> None:
        self._values[name] = value

    def lookup(self, path: str) -> Any:
        """`user.name` looks up "name" in the dictionary "user"."""
        value: Any = self._values
        for part in path.split("."):
            if not isinstance(value, dict) or part not in value:
                raise TemplateError(f"unknown name: {path}")
            value = value[part]
        return value
