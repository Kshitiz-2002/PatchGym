"""Decides whether a diff fixes a task. Runs in a new container the agent never saw."""

import ast

from patchgym.docker_sandbox import DockerSandbox, SandboxError
from patchgym.env import Score
from patchgym.sandbox import CaseResult, trim_output
from patchgym.tasks import Task
from patchgym.workspace import Files

# This test must fail. If it passes, the project has tampered with pytest itself.
CANARY = "hidden_tests/test_zz_canary.py"
CANARY_TEST = f"{CANARY}::test_must_fail"
CANARY_CODE = "def test_must_fail():\n    raise AssertionError('expected')\n"


def expected_tests(hidden_tests: Files) -> set[str]:
    """Test functions that must report a pass, read from the source on the host."""
    return {
        f"{path}::{node.name}"
        for path, text in hidden_tests.items()
        for node in ast.parse(text).body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    }


def judge(cases: list[CaseResult] | None, expected: set[str]) -> tuple[bool, str]:
    """Success needs evidence: every hidden test present and passed, and the canary failed."""
    if cases is None:
        return False, "pytest did not report back (crash, early exit or time limit)"
    outcomes = {case.test_id: case.outcome for case in cases}
    if outcomes.pop(CANARY_TEST, None) != "failed":
        return False, "the canary test did not fail, so the results cannot be trusted"
    hidden = {name: result for name, result in outcomes.items() if name.startswith("hidden_tests")}
    bad = sorted(name for name, result in hidden.items() if result != "passed")
    if bad:
        return False, f"{len(bad)} of {len(hidden)} hidden tests did not pass"
    missing = expected - {name.split("[")[0] for name in hidden}
    if missing:
        return False, f"{len(missing)} hidden tests did not run"
    return True, "all hidden tests passed"


def score_runs(task: Task, diff: str, runs: int) -> list[Score]:
    """Apply the diff to a clean copy, restore the tests, add the hidden ones, run them.

    More than one run is only used by the validator, to catch flaky tests.
    """
    with DockerSandbox() as sandbox:
        sandbox.load(task.project)
        if diff:
            try:
                sandbox.apply_diff(diff)
            except SandboxError as error:
                failed = Score(passed=False, reason=f"the diff does not apply: {error}")
                return [failed] * runs
        sandbox.restore_test_files(task.project)
        sandbox.add({**task.hidden_tests, CANARY: CANARY_CODE})
        return [_run_once(task, sandbox) for _ in range(runs)]


def _run_once(task: Task, sandbox: DockerSandbox) -> Score:
    report = sandbox.pytest("tests", "hidden_tests")
    passed, reason = judge(report.cases, expected_tests(task.hidden_tests))
    return Score(
        passed=passed,
        reason=reason,
        cases=[case for case in report.cases or [] if case.test_id != CANARY_TEST],
        output=trim_output(report.output),
    )


def score(task: Task, diff: str) -> Score:
    return score_runs(task, diff, runs=1)[0]
