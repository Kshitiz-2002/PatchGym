"""What the environment needs from a sandbox, and an in-memory fake for unit tests."""

from collections.abc import Callable
from typing import Literal, Protocol

from pydantic import BaseModel

from patchgym.workspace import Files

MAX_OUTPUT_CHARS = 4000


class CaseResult(BaseModel):
    """The outcome of one test case."""

    test_id: str
    outcome: Literal["passed", "failed", "skipped"]
    phase: Literal["collect", "setup", "call", "teardown"]
    exception: str = ""


class PytestReport(BaseModel):
    output: str
    # None means pytest never reported back: it crashed, was killed, or something in the
    # project ended the process early. That is never treated as success.
    cases: list[CaseResult] | None
    timed_out: bool = False


class Sandbox(Protocol):
    def run_tests(self, files: Files) -> PytestReport:
        """Run the visible tests against exactly these files."""

    def close(self) -> None: ...


class FakeSandbox:
    """Runs nothing. A function decides the report, so unit tests need no Docker."""

    def __init__(self, decide: Callable[[Files], PytestReport] | None = None) -> None:
        self.decide = decide or (lambda files: PytestReport(output="1 passed", cases=[]))
        self.closed = False

    def run_tests(self, files: Files) -> PytestReport:
        return self.decide(files)

    def close(self) -> None:
        self.closed = True


def trim_output(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    """Keep the start and, mostly, the end, where pytest prints its summary."""
    if len(text) <= limit:
        return text
    head = limit // 4
    tail = limit - head
    return f"{text[:head]}\n... {len(text) - limit} characters cut ...\n{text[-tail:]}"
