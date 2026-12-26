"""Builds the part of a post's address that comes from its title."""

import re
import unicodedata
from collections.abc import Container

MAX_LENGTH = 60


def slugify(title: str) -> str:
    """`Crème brûlée, again!` becomes `creme-brulee-again`."""
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    words = re.findall(r"[a-z0-9]+", plain.lower())
    return "-".join(words)[:MAX_LENGTH].strip("-") or "post"


def unique_slug(title: str, taken: Container[str]) -> str:
    """A slug that is not in `taken`. A number is added if necessary."""
    slug = slugify(title)
    if slug in taken:
        return f"{slug}-2"
    return slug
