"""Scripts for the fake provider, so that a full run can be rehearsed without an API.

The scripts are made from the reference fixes. They play through every kind of ending. All
systems get the same behaviour for the same task and run, so a fake report cannot look as if
one system were better than another.
"""

import json
from typing import Any

from patchgym.tasks import Task
from patchgym.workspace import changed_files, patch_to_edits

BEHAVIOURS = ("solve", "wrong file", "solve", "wrong fix", "break", "format", "endless")


def demo_script(task: Task, system: str, number: int, max_steps: int) -> list[str]:
    behaviour = BEHAVIOURS[number % len(BEHAVIOURS)]
    if behaviour == "format":
        return ["Sorry, <b>this</b> is not JSON."] * 3
    edits = _edits(task, behaviour)
    if system == "one_shot":
        return [json.dumps({"thought": f"scripted: {behaviour}", "edits": edits})]
    if behaviour == "endless":
        return [_turn(behaviour, name="list_files")] * max_steps
    turns = [_turn(behaviour, name="read_file", path=edits[0]["path"])]
    turns += [_turn(behaviour, name="edit_file", **edit) for edit in edits]
    if system == "agent":
        turns.append(_turn(behaviour, name="run_tests"))
    return [*turns, _turn(behaviour, name="submit")]


def _turn(behaviour: str, **action: Any) -> str:
    return json.dumps({"thought": f"scripted: {behaviour}", "action": action})


def _edits(task: Task, behaviour: str) -> list[dict[str, str]]:
    fix = [edit.model_dump(exclude={"name"}) for edit in patch_to_edits(task.solution)]
    if behaviour == "solve":
        return fix
    if behaviour == "wrong file":
        fixed = changed_files(task.solution)
        path = next(p for p, text in sorted(task.project.items()) if text and p not in fixed)
    else:
        path = fix[0]["path"]
    text = task.project[path]
    added = "raise RuntimeError('broken on purpose')\n" if behaviour == "break" else "# checked\n"
    return [{"path": path, "old": text, "new": text + added}]
