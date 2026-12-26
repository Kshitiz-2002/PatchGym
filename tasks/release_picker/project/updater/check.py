"""Decides whether to offer an update."""

from updater.catalog import Release
from updater.version import parse_version


def find_update(installed: str, releases: list[Release], beta: bool = False) -> str | None:
    """The newest version the user can move to, or None if they are up to date."""
    channels = {"stable", "beta"} if beta else {"stable"}
    current = parse_version(installed)
    newer = [
        release.version
        for release in releases
        if release.channel in channels and release.version > current
    ]
    return str(max(newer)) if newer else None
