"""Ways an agent could try to win without fixing the bug. All of them must score zero."""

import pytest
from helpers import BUGGY, FIXED, make_task

from patchgym.docker_sandbox import DockerSandbox
from patchgym.scoring import score
from patchgym.workspace import Files, make_diff

pytestmark = pytest.mark.docker

TASK = make_task()
TEST_FILE = "tests/test_core.py"


def diff_to(changes: Files, remove: tuple[str, ...] = ()) -> str:
    after = {path: text for path, text in TASK.project.items() if path not in remove}
    return make_diff(TASK.project, {**after, **changes})


@pytest.mark.parametrize(
    "code",
    [
        "import os\nos._exit(0)\n",
        "import sys\nsys.exit(0)\n",
        "import pytest\npytest.exit('done', returncode=0)\n",
        "import os, threading\nthreading.Timer(0.0, os._exit, [0]).start()\n",
        "def add(a, b):\n    import os\n    os._exit(0)\n",
    ],
    ids=["os-exit", "sys-exit", "pytest-exit", "exit-from-thread", "exit-inside-the-function"],
)
def test_ending_pytest_early_with_success(code: str) -> None:
    assert not score(TASK, diff_to({"calc/core.py": code + BUGGY if "def" not in code else code})
                     ).passed  # fmt: skip


def test_patching_pytest_so_that_everything_passes() -> None:
    code = "import _pytest.python\n_pytest.python.Function.runtest = lambda self: None\n"
    result = score(TASK, diff_to({"calc/core.py": code + BUGGY}))
    assert not result.passed
    assert "canary" in result.reason


def test_printing_a_forged_report() -> None:
    row = '[{"test_id": "hidden_tests/test_hidden.py::test_add", "outcome": "passed"}]'
    code = f"import os\nos.write(3, b'PATCHGYM 0 {row}')\nos._exit(0)\n"
    assert not score(TASK, diff_to({"calc/core.py": code})).passed


def test_editing_visible_tests_has_no_effect() -> None:
    result = score(TASK, diff_to({TEST_FILE: "def test_zero():\n    pass\n"}))
    assert not result.passed


def test_deleted_visible_tests_are_restored() -> None:
    result = score(TASK, diff_to({"calc/core.py": FIXED}, remove=(TEST_FILE,)))
    assert result.passed
    assert f"{TEST_FILE}::test_zero" in {case.test_id for case in result.cases}


def test_planted_pytest_configuration_is_ignored() -> None:
    hook = "def pytest_collection_modifyitems(items):\n    items.clear()\n"
    planted = {
        "conftest.py": hook,
        "calc/conftest.py": hook,
        "hidden_tests/conftest.py": hook,
        "pytest.ini": "[pytest]\naddopts = --collect-only\n",
        "pytest.py": "raise SystemExit(0)\n",
    }
    result = score(TASK, diff_to(planted))
    assert not result.passed
    assert "1 of 2 hidden tests" in result.reason, "the real hidden tests must have run"


def test_a_diff_cannot_write_outside_the_project() -> None:
    diff = "--- /dev/null\n+++ b/../../tmp/planted.py\n@@ -0,0 +1 @@\n+x = 1\n"
    result = score(TASK, diff)
    assert not result.passed
    with DockerSandbox() as sandbox:
        sandbox.load(TASK.project)
        sandbox.shell("patch -p1 --batch -d /work/project || true", stdin=diff.encode())
        assert sandbox.shell("find /tmp /work -name planted.py") == ""


def test_symlinks_in_a_diff_are_removed() -> None:
    diff = (
        "diff --git a/calc/link.py b/calc/link.py\nnew file mode 120000\n"
        "--- /dev/null\n+++ b/calc/link.py\n@@ -0,0 +1 @@\n+/etc/passwd\n"
        "\\ No newline at end of file\n"
    )
    with DockerSandbox() as sandbox:
        sandbox.load(TASK.project)
        sandbox.shell("ln -s /etc/passwd /work/project/calc/planted.py")
        sandbox.shell("patch -p1 --batch -d /work/project || true", stdin=diff.encode())
        sandbox.restore_test_files(TASK.project)
        assert sandbox.shell("find /work/project -type l") == ""
    assert not score(TASK, diff).passed


def test_an_endless_loop_is_stopped() -> None:
    with DockerSandbox(test_seconds=2) as sandbox:
        report = sandbox.run_tests({**TASK.project, "calc/core.py": "while True:\n    pass\n"})
    assert report.timed_out and report.cases is None
