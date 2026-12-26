"""The validator must reject broken tasks. No Docker needed."""

from helpers import make_task

from patchgym.env import Score
from patchgym.sandbox import CaseResult
from patchgym.tasks import load_tasks
from patchgym.validate import check_after, check_before, check_files


def score_of(*rows: tuple[str, str, str, str]) -> Score:
    cases = [
        CaseResult.model_validate(
            {"test_id": test_id, "outcome": outcome, "phase": phase, "exception": exception}
        )
        for test_id, outcome, phase, exception in rows
    ]
    return Score(passed=False, reason="", cases=cases)


GUARD = ("hidden_tests/h.py::test_guard", "passed", "call", "")
BUG = ("hidden_tests/h.py::test_bug", "failed", "call", "AssertionError")
VISIBLE = ("tests/t.py::test_v", "passed", "call", "")


def test_a_good_task_has_no_problems() -> None:
    assert check_before(score_of(GUARD, BUG, VISIBLE)) == []
    assert check_files(make_task()) == []


def test_failures_that_are_not_the_bug_are_rejected() -> None:
    import_error = (BUG[0], "failed", "call", "ImportError")
    setup_error = (BUG[0], "failed", "setup", "AssertionError")
    for case in (import_error, setup_error):
        assert "not the bug" in check_before(score_of(GUARD, case))[0]


def test_other_problems_before_the_fix() -> None:
    assert "no hidden test fails" in check_before(score_of(GUARD))[0]
    assert "every hidden test fails" in check_before(score_of(BUG))[0]
    visible_failure = (VISIBLE[0], "failed", "call", "AssertionError")
    assert "a visible test fails" in check_before(score_of(GUARD, BUG, visible_failure))[0]


def test_a_failure_after_the_fix_is_reported() -> None:
    passed = Score(passed=True, reason="", cases=score_of(GUARD, VISIBLE).cases)
    assert check_after(passed) == []
    assert check_after(score_of(GUARD, BUG)) != []


def test_static_checks() -> None:
    task = make_task()
    small = task.model_copy(update={"project": {"calc/core.py": task.project["calc/core.py"]}})
    assert "3 to 8" in check_files(small)[0]
    leaky = task.model_copy(update={"issue": "The bug is in core.py"})
    assert "names the file" in check_files(leaky)[0]


def test_every_task_on_disk_passes_the_static_checks() -> None:
    assert {task_id: check_files(task) for task_id, task in load_tasks().items()} == {
        task_id: [] for task_id in load_tasks()
    }
