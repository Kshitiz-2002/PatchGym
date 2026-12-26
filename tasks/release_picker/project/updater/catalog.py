"""The published releases."""

from dataclasses import dataclass

from updater.version import Version, parse_version


@dataclass(frozen=True)
class Release:
    version: Version
    channel: str = "stable"


def read_catalog(lines: list[str]) -> list[Release]:
    """Each line is a version, optionally followed by a channel: `2.0.0 beta`."""
    releases = []
    for line in lines:
        version, _, channel = line.strip().partition(" ")
        releases.append(Release(parse_version(version), channel.strip() or "stable"))
    return releases
