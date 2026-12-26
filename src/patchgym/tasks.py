"""The task format and how tasks are loaded from disk."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from patchgym.workspace import Files

REPO_ROOT = Path(__file__).resolve().parents[2]
TASKS_DIR = REPO_ROOT / "tasks"

Difficulty = Literal["easy", "medium", "hard"]
DIFFICULTIES: tuple[Difficulty, ...] = ("easy", "medium", "hard")


class TaskInfo(BaseModel):
    """The contents of task.json."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    difficulty: Difficulty
    bug_type: str
    review_status: Literal["needs human check", "approved"]


class Task(BaseModel):
    info: TaskInfo
    issue: str
    project: Files
    hidden_tests: Files
    solution: str

    @property
    def id(self) -> str:
        return self.info.id


def is_test_file(path: str) -> bool:
    """Files the scorer always restores: visible tests and anything that configures pytest."""
    name = path.rsplit("/", 1)[-1]
    config = {"conftest.py", "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini"}
    return path.startswith("tests/") or name in config


def read_tree(folder: Path) -> Files:
    """Read a folder of text files. Compiled files and caches are skipped."""
    files: Files = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlinks are not allowed in tasks: {path}")
        if path.is_file() and "__pycache__" not in path.parts:
            files[path.relative_to(folder).as_posix()] = path.read_text(encoding="utf-8")
    return files


def load_task(folder: Path) -> Task:
    info = TaskInfo.model_validate_json((folder / "task.json").read_text(encoding="utf-8"))
    if info.id != folder.name:
        raise ValueError(f"{folder.name}/task.json has id {info.id!r}")
    return Task(
        info=info,
        issue=(folder / "issue.md").read_text(encoding="utf-8"),
        project=read_tree(folder / "project"),
        hidden_tests={
            f"hidden_tests/{path}": text
            for path, text in read_tree(folder / "hidden_tests").items()
        },
        solution=(folder / "solution.patch").read_text(encoding="utf-8"),
    )


def load_tasks(tasks_dir: Path = TASKS_DIR) -> dict[str, Task]:
    """All tasks by id, easy ones first."""
    folders = [path.parent for path in tasks_dir.glob("*/task.json")]
    tasks = [load_task(folder) for folder in folders]
    tasks.sort(key=lambda task: (DIFFICULTIES.index(task.info.difficulty), task.id))
    return {task.id: task for task in tasks}
