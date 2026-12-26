"""validate_tasks: checks that every task is a fair test of the bug it describes."""

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from patchgym.actions import ActionError
from patchgym.docker_sandbox import MAX_CONTAINERS, build_image
from patchgym.env import Score
from patchgym.scoring import score_runs
from patchgym.tasks import Task, is_test_file, load_tasks
from patchgym.workspace import Workspace, changed_files, patch_to_edits

RUNS = 3

# A hidden test failing with one of these points at a missing name or a broken setup,
# not at wrong behaviour.
SETUP_EXCEPTIONS = {
    "ImportError", "ModuleNotFoundError", "SyntaxError", "NameError", "AttributeError",
    "FileNotFoundError",
}  # fmt: skip


def check_files(task: Task) -> list[str]:
    """Checks that need no container."""
    problems = []
    if not 3 <= len(task.project) <= 8:
        problems.append(f"the project has {len(task.project)} files, expected 3 to 8")
    touched = changed_files(task.solution)
    if not touched:
        problems.append("the solution changes nothing")
    if any(is_test_file(path) or path not in task.project for path in touched):
        problems.append("the solution must only edit existing, non-test files")
    for path in touched:
        name = path.rsplit("/", 1)[-1]
        if name in task.issue:
            problems.append(f"the issue names the file with the bug ({name})")
    workspace = Workspace(task.project)
    try:
        for edit in patch_to_edits(task.solution):
            workspace.edit_file(edit.path, edit.old, edit.new)
    except ActionError as error:
        problems.append(f"the fix cannot be made with edit_file: {error}")
    return problems


def check_before(score: Score) -> list[str]:
    """Without the fix: visible tests pass, some hidden tests fail, for the right reason."""
    if not score.cases:
        return [f"before the fix: {score.reason}"]
    problems = []
    failed = [case for case in score.cases if case.outcome != "passed"]
    hidden_failures = [case for case in failed if case.test_id.startswith("hidden_tests")]
    hidden_total = sum(case.test_id.startswith("hidden_tests") for case in score.cases)
    if not hidden_failures:
        problems.append("before the fix: no hidden test fails")
    if len(hidden_failures) == hidden_total:
        problems.append("before the fix: every hidden test fails, so the setup may be broken")
    if len(failed) > len(hidden_failures):
        problems.append("before the fix: a visible test fails")
    for case in failed:
        if case.phase != "call" or case.exception in SETUP_EXCEPTIONS:
            problems.append(
                f"before the fix: {case.test_id} fails in {case.phase} "
                f"with {case.exception or 'an error'}, which is not the bug"
            )
    return problems


def check_after(score: Score) -> list[str]:
    """With the fix: everything passes."""
    if not score.passed:
        return [f"after the fix: {score.reason}"]
    bad = [case.test_id for case in score.cases if case.outcome != "passed"]
    return [f"after the fix: {test_id} does not pass" for test_id in bad]


def check_task(task: Task) -> list[str]:
    problems = check_files(task)
    before = score_runs(task, "", RUNS)
    after = score_runs(task, task.solution, RUNS)
    for run in before:
        problems += check_before(run)
    for run in after:
        problems += check_after(run)
    for runs in (before, after):
        if any(run.cases != runs[0].cases for run in runs):
            problems.append("results differ between runs: a test is flaky")
    return list(dict.fromkeys(problems))


def main() -> None:
    parser = argparse.ArgumentParser(prog="validate_tasks", description=__doc__)
    parser.add_argument("task_ids", nargs="*", help="default: all tasks")
    wanted = parser.parse_args().task_ids
    tasks = load_tasks()
    chosen = [tasks[task_id] for task_id in wanted] if wanted else list(tasks.values())

    started = time.monotonic()
    build_image()
    failures = 0
    # Each check uses one container at a time.
    with ThreadPoolExecutor(MAX_CONTAINERS) as pool:
        for task, problems in zip(chosen, pool.map(check_task, chosen), strict=True):
            print(f"{'FAIL' if problems else 'ok  '} {task.info.difficulty:6} {task.id}")
            for problem in problems:
                print(f"       - {problem}")
            failures += bool(problems)
    seconds = time.monotonic() - started
    print(
        f"{len(chosen) - failures} of {len(chosen)} tasks valid, {RUNS} runs each, {seconds:.0f}s"
    )
    sys.exit(1 if failures else 0)
