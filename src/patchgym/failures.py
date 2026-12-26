"""Puts every failed episode in one class, by fixed rules that are checked in this order."""

from patchgym.env import Score
from patchgym.workspace import changed_files

FORMAT = "format errors"
LIMIT = "ran out of steps"  # or of tokens or time; the stop reason tells which
WRONG_DIAGNOSIS = "wrong diagnosis"
BROKE_TESTS = "broke other tests"
WRONG_FIX = "right file but wrong fix"

FAILURE_CLASSES = (WRONG_DIAGNOSIS, WRONG_FIX, BROKE_TESTS, LIMIT, FORMAT)


def classify(stop_reason: str, diff: str, solution: str, score: Score) -> str | None:
    """None for a success."""
    if score.passed:
        return None
    if stop_reason == "format_error":
        return FORMAT
    if stop_reason.endswith("_limit"):
        return LIMIT
    if not set(changed_files(diff)) & set(changed_files(solution)):
        return WRONG_DIAGNOSIS
    # Visible tests pass on the buggy project, so a failing one was broken by the diff. If
    # nothing was reported at all, the project no longer runs.
    visible = [case for case in score.cases if case.test_id.startswith("tests/")]
    if not visible or any(case.outcome != "passed" for case in visible):
        return BROKE_TESTS
    return WRONG_FIX
