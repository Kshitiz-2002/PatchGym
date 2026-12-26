"""Version numbers such as 1.4.2."""

import re
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Version:
    major: str
    minor: str
    patch: str

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def parse_version(text: str) -> Version:
    """Accepts `1.4.2` and `v1.4.2`."""
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text.strip())
    if match is None:
        raise ValueError(f"not a version: {text!r}")
    return Version(*match.groups())
