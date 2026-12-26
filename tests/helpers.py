"""A tiny in-memory task used by the unit tests."""

from patchgym.env import PatchGymEnv, Score
from patchgym.sandbox import FakeSandbox
from patchgym.tasks import Task, TaskInfo

BUGGY = "def add(a, b):\n    return a - b\n"
FIXED = "def add(a, b):\n    return a + b\n"
SOLUTION = (
    "--- a/calc/core.py\n+++ b/calc/core.py\n@@ -1,2 +1,2 @@\n"
    " def add(a, b):\n-    return a - b\n+    return a + b\n"
)


def make_task(task_id: str = "calc") -> Task:
    return Task(
        info=TaskInfo(
            id=task_id,
            title="Adding subtracts",
            difficulty="easy",
            bug_type="wrong operator",
            review_status="needs human check",
        ),
        issue="Adding two numbers gives the wrong answer.\n",
        project={
            "calc/__init__.py": "",
            "calc/core.py": BUGGY,
            "tests/test_core.py": (
                "from calc.core import add\n\n\ndef test_zero():\n    assert add(1, 0) == 1\n"
            ),
        },
        hidden_tests={
            "hidden_tests/test_hidden.py": (
                "from calc.core import add\n\n\n"
                "def test_add():\n    assert add(2, 3) == 5\n\n\n"
                "def test_zero():\n    assert add(1, 0) == 1\n"
            )
        },
        solution=SOLUTION,
    )


def fake_score(task: Task, diff: str) -> Score:
    """Passes when the diff contains the fixed line. No Docker involved."""
    passed = "+    return a + b" in diff
    return Score(passed=passed, reason="all hidden tests passed" if passed else "failed")


def make_env(**options: object) -> PatchGymEnv:
    task = make_task()
    return PatchGymEnv({task.id: task}, FakeSandbox, fake_score, **options)  # type: ignore[arg-type]
