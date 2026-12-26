"""The project as the agent sees it: a dictionary of path -> text, held on the host.

The agent never touches a real file system. A path is only a key in this dictionary, so
"../secret", absolute paths and symlinks have nothing to reach. The Docker container gets
a copy of these files whenever tests run, and nothing is ever read back from it.
"""

import difflib
import itertools
import re
from pathlib import PurePosixPath

from patchgym.actions import ActionError, EditFile

MAX_READ_LINES = 400
MAX_SEARCH_HITS = 50

Files = dict[str, str]


def clean_path(path: str) -> str:
    """Return a normal relative path, or raise if it points outside the project."""
    parts = PurePosixPath(path).parts
    if not parts or path.startswith("/") or "\\" in path or ":" in path or ".." in parts:
        raise ActionError(f"Path {path!r} is not a relative path inside the project")
    return "/".join(parts)


class Workspace:
    def __init__(self, files: Files) -> None:
        self.original = dict(files)
        self.files = dict(files)

    def _text(self, path: str) -> tuple[str, str]:
        path = clean_path(path)
        if path not in self.files:
            raise ActionError(f"No such file: {path!r}. Use list_files to see the paths")
        return path, self.files[path]

    def list_files(self) -> str:
        return "\n".join(sorted(self.files))

    def read_file(self, path: str, start: int = 1, end: int | None = None) -> str:
        path, text = self._text(path)
        lines = text.splitlines()
        if not lines:
            return f"{path} is empty"
        if start > len(lines):
            raise ActionError(f"{path} has only {len(lines)} lines")
        last = min(end or len(lines), len(lines), start + MAX_READ_LINES - 1)
        if last < start:
            raise ActionError("end must not be smaller than start")
        shown = [f"{number:4} | {lines[number - 1]}" for number in range(start, last + 1)]
        return f"{path}, lines {start}-{last} of {len(lines)}\n" + "\n".join(shown)

    def search(self, text: str) -> str:
        hits = [
            f"{path}:{number}: {line.strip()}"
            for path in sorted(self.files)
            for number, line in enumerate(self.files[path].splitlines(), start=1)
            if text in line
        ]
        if not hits:
            return f"No line contains {text!r}"
        if len(hits) > MAX_SEARCH_HITS:
            more = len(hits) - MAX_SEARCH_HITS
            hits = [*hits[:MAX_SEARCH_HITS], f"... and {more} more"]
        return "\n".join(hits)

    def edit_file(self, path: str, old: str, new: str) -> str:
        path, text = self._text(path)
        first = text.find(old)
        if first == -1:
            raise ActionError(f"The old text was not found in {path}. It must match exactly")
        if text.find(old, first + 1) != -1:
            raise ActionError(f"The old text occurs more than once in {path}. Include more lines")
        if old == new:
            raise ActionError("old and new are the same")
        try:
            new.encode("utf-8")
        except UnicodeEncodeError as error:
            raise ActionError("The new text is not valid Unicode") from error
        self.files[path] = text[:first] + new + text[first + len(old) :]
        return f"Edited {path}"

    def diff(self) -> str:
        return make_diff(self.original, self.files)


def _split_lines(text: str) -> list[str]:
    """Split on newlines only. str.splitlines also splits on form feeds, which breaks patches."""
    return re.findall(r"[^\n]*\n|[^\n]+", text)


def make_diff(before: Files, after: Files) -> str:
    """A unified diff that `patch -p1` accepts."""
    out: list[str] = []
    for path in sorted(before.keys() | after.keys()):
        old = _split_lines(before.get(path, ""))
        new = _split_lines(after.get(path, ""))
        from_name = f"a/{path}" if path in before else "/dev/null"
        to_name = f"b/{path}" if path in after else "/dev/null"
        for line in difflib.unified_diff(old, new, from_name, to_name):
            if line.endswith("\n"):
                out.append(line)
            else:
                out.append(line + "\n\\ No newline at end of file\n")
    return "".join(out)


def changed_files(diff: str) -> list[str]:
    """Paths a unified diff touches."""
    paths = set()
    lines = diff.splitlines()
    for before, after in itertools.pairwise(lines):
        if before.startswith("--- ") and after.startswith("+++ "):
            name = after[4:] if after[4:] != "/dev/null" else before[4:]
            paths.add(name.split("/", 1)[1])
    return sorted(paths)


def patch_to_edits(diff: str) -> list[EditFile]:
    """Turn each hunk of a unified diff into the edit_file action that does the same."""
    edits: list[EditFile] = []
    path, old, new = "", "", ""

    def finish_hunk() -> None:
        if old or new:
            edits.append(EditFile(name="edit_file", path=path, old=old, new=new))

    for line in diff.splitlines(keepends=True):
        if line.startswith(("--- ", "+++ ", "@@")):
            finish_hunk()
            old = new = ""
            if line.startswith("+++ "):
                path = line[4:].strip().split("/", 1)[1]
        elif line.startswith("-"):
            old += line[1:]
        elif line.startswith("+"):
            new += line[1:]
        elif line.startswith(" "):
            old += line[1:]
            new += line[1:]
    finish_hunk()
    return edits
