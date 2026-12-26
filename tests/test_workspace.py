import pytest

from patchgym.actions import ActionError
from patchgym.workspace import Workspace, changed_files, make_diff, patch_to_edits


@pytest.fixture
def workspace() -> Workspace:
    return Workspace({"a.py": "one\ntwo\ntwo\n", "pkg/b.py": "x = 1\n", "empty.py": ""})


@pytest.mark.parametrize(
    "path",
    ["../secret", "pkg/../../secret", "/etc/passwd", "C:\\Windows", "C:/x", "..\\x", "", "."],
)
def test_paths_outside_the_project_are_refused(workspace: Workspace, path: str) -> None:
    with pytest.raises(ActionError, match="not a relative path"):
        workspace.read_file(path)
    with pytest.raises(ActionError, match="not a relative path"):
        workspace.edit_file(path, "one", "1")


def test_read_file_numbers_lines_and_honours_the_range(workspace: Workspace) -> None:
    text = workspace.read_file("./a.py", 2, 2)
    assert text == "a.py, lines 2-2 of 3\n   2 | two"
    assert workspace.read_file("empty.py") == "empty.py is empty"


def test_read_file_errors_are_clear(workspace: Workspace) -> None:
    with pytest.raises(ActionError, match="No such file"):
        workspace.read_file("hidden_tests/test_hidden.py")
    with pytest.raises(ActionError, match="only 3 lines"):
        workspace.read_file("a.py", 9)
    with pytest.raises(ActionError, match="end must not"):
        workspace.read_file("a.py", 3, 1)


def test_search(workspace: Workspace) -> None:
    assert workspace.search("two") == "a.py:2: two\na.py:3: two"
    assert "No line contains" in workspace.search("absent")


def test_edit_needs_exactly_one_match(workspace: Workspace) -> None:
    with pytest.raises(ActionError, match="more than once"):
        workspace.edit_file("a.py", "two", "2")
    with pytest.raises(ActionError, match="not found"):
        workspace.edit_file("a.py", "three", "3")
    with pytest.raises(ActionError, match="the same"):
        workspace.edit_file("a.py", "one", "one")
    with pytest.raises(ActionError, match="Unicode"):
        workspace.edit_file("a.py", "one", "\ud800")
    workspace.edit_file("a.py", "one\ntwo\n", "1\n")
    assert workspace.files["a.py"] == "1\ntwo\n"


def test_diff_lists_changed_files_only(workspace: Workspace) -> None:
    assert workspace.diff() == ""
    workspace.edit_file("pkg/b.py", "x = 1", "x = 2")
    assert workspace.diff().splitlines()[:2] == ["--- a/pkg/b.py", "+++ b/pkg/b.py"]
    assert changed_files(workspace.diff()) == ["pkg/b.py"]


def test_diff_marks_a_missing_final_newline() -> None:
    diff = make_diff({"a.py": "x\n"}, {"a.py": "x\ny"})
    assert diff.endswith("+y\n\\ No newline at end of file\n")


def test_patch_to_edits_replays_a_patch() -> None:
    before = {"a.py": "".join(f"line {n}\n" for n in range(30)), "b.py": "x\ny\n"}
    after = {
        "a.py": before["a.py"].replace("line 3\n", "three\n").replace("line 25\n", ""),
        "b.py": "x\nnew\ny\n",
    }
    workspace = Workspace(before)
    for edit in patch_to_edits(make_diff(before, after)):
        workspace.edit_file(edit.path, edit.old, edit.new)
    assert workspace.files == after
