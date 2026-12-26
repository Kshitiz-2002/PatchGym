"""Freezes code, prompts and tasks for a run, and notices when they change."""

import hashlib
import subprocess
from pathlib import Path

from patchgym.tasks import REPO_ROOT

FROZEN = ("src", "docker", "tasks", "pyproject.toml")


class FreezeError(Exception):
    """The run must not start or continue."""


def fingerprint(root: Path = REPO_ROOT) -> str:
    """A hash over every frozen file: its path and its content."""
    digest = hashlib.sha256()
    for name in FROZEN:
        top = root / name
        for path in [top] if top.is_file() else sorted(top.rglob("*")):
            relative = path.relative_to(root).as_posix()
            if path.is_file() and "__pycache__" not in relative and ".egg-info" not in relative:
                content = path.read_bytes().replace(b"\r\n", b"\n")
                digest.update(f"{relative}\0{len(content)}\0".encode())
                digest.update(content)
    return digest.hexdigest()


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def current_commit() -> str:
    return _git("rev-parse", "HEAD")


def uncommitted_changes() -> str:
    return _git("status", "--porcelain", "--", *FROZEN)
