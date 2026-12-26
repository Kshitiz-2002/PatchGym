"""Every prompt, in one place. The systems share all text that can be shared."""

from patchgym.workspace import Files

SHARED = """\
You fix bugs in small Python projects. You get a bug report from a user. Find the cause and \
fix it with the smallest sensible change. Hidden tests decide whether the bug is fixed and \
whether everything else still works. Changes to files in tests/ are ignored by the scoring.

Reply with one JSON object and nothing else."""

EDIT_RULE = (
    "`old` must be copied exactly from the file, including indentation, and must occur "
    "exactly once in it. Include enough surrounding lines to make it unique."
)

ONE_SHOT = f"""{SHARED}

You see the whole project and answer once. Format:
{{"thought": "short reasoning", "edits": [{{"path": "...", "old": "...", "new": "..."}}]}}

Edits are applied in order. {EDIT_RULE}"""

ACTION_HELP = {
    "list_files": '{"name": "list_files"}: lists the project\'s files',
    "read_file": '{"name": "read_file", "path": "...", "start": 1, "end": 80}: shows numbered '
    "lines; start and end are optional; the line numbers are not part of the file",
    "search": '{"name": "search", "text": "..."}: finds lines that contain the text',
    "edit_file": '{"name": "edit_file", "path": "...", "old": "...", "new": "..."}: replaces '
    f"text. {EDIT_RULE}",
    "run_tests": '{"name": "run_tests"}: runs the visible tests in tests/. They pass before '
    "the fix, so to see the bug you can first add a test to an existing test file",
    "submit": '{"name": "submit"}: ends the work and starts the scoring',
}


def agent_prompt(actions: tuple[str, ...], max_steps: int) -> str:
    listed = "\n".join(f"- {ACTION_HELP[name]}" for name in actions)
    return f"""{SHARED}

You work in steps. Each reply contains one action, and you then see its result. Format:
{{"thought": "short reasoning", "action": {{"name": "...", ...}}}}

Actions:
{listed}

You have {max_steps} steps. Submit when the bug is fixed."""


def one_shot_request(observation: str, files: Files) -> str:
    code = "\n".join(f"=== {path} ===\n{files[path]}" for path in sorted(files))
    return f"{observation}\n\n{code}"


def step_result(text: str, steps_left: int) -> str:
    return f"{text}\n\n({steps_left} steps left)"


def format_problem(problem: str) -> str:
    return f"Your reply could not be used: {problem}\nReply with one JSON object in the format."
