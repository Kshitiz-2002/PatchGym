"""Address patterns such as `/users/<id>/posts`."""

from dataclasses import dataclass


def split_path(path: str) -> list[str]:
    return [part for part in path.split("/") if part]


@dataclass(frozen=True)
class Pattern:
    text: str

    @property
    def parts(self) -> list[str]:
        return split_path(self.text)

    def match(self, path: str) -> dict[str, str] | None:
        """The values of the placeholders, or None if the path does not fit."""
        given = split_path(path)
        if len(given) != len(self.parts):
            return None
        values = {}
        for part, value in zip(self.parts, given):
            if is_placeholder(part):
                values[part[1:-1]] = value
            elif part != value:
                return None
        return values

    def rank(self) -> tuple[int, int]:
        """Patterns with a lower rank are tried first."""
        return (-len(self.parts), len(self.text))


def is_placeholder(part: str) -> bool:
    return part.startswith("<") and part.endswith(">")
