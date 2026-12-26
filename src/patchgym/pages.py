"""Static HTML pages: the task review page, the results index and the episode replays.

Everything that comes from a model, a task or a test run goes through `escape`, and the pages
carry a policy that forbids scripts altogether. Model output is only ever shown as text.
"""

from html import escape
from pathlib import Path

from patchgym.tasks import Task

STYLE = """
:root { color-scheme: light dark; --line: #8885; --soft: #8882; --add: #2a92; --del: #d332; }
body { font: 16px/1.5 system-ui, sans-serif; max-width: 1000px; margin: 2rem auto;
  padding: 0 1rem; }
pre { background: var(--soft); padding: .75rem; border-radius: 6px; overflow-x: auto;
  font-size: 13px; line-height: 1.45; }
pre.wrap { white-space: pre-wrap; overflow-wrap: anywhere; }
table { border-collapse: collapse; width: 100%; }
th, td { text-align: left; padding: .35rem .6rem; border-bottom: 1px solid var(--line); }
article { border-top: 2px solid var(--line); margin-top: 2.5rem; }
summary { cursor: pointer; padding: .25rem 0; }
.add { background: var(--add); display: block; } .del { background: var(--del); display: block; }
.tag { border: 1px solid var(--line); border-radius: 99px; padding: 0 .6rem; font-size: 13px; }
.fake { background: #b30; color: #fff; padding: .6rem 1rem; border-radius: 6px; }
.scroll { overflow-x: auto; }
.step { display: none; } .step:target, #all:target .step { display: block; }
nav a { margin-right: 1rem; }
"""


def page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{escape(title)}</title>
<style>{STYLE}</style>
</head>
<body>
{body}
</body>
</html>
"""


def write_page(path: Path, title: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page(title, body), encoding="utf-8", newline="\n")


def text_block(text: str) -> str:
    return f'<pre class="wrap">{escape(text)}</pre>'


def code_block(text: str) -> str:
    return f"<pre>{escape(text)}</pre>"


def diff_block(diff: str) -> str:
    rows = []
    for line in diff.splitlines():
        kind = {"+": "add", "-": "del"}.get(line[:1])
        if kind and not line.startswith(("+++ ", "--- ")):
            rows.append(f'<span class="{kind}">{escape(line)}</span>')
        else:
            rows.append(escape(line) + "\n")
    return f"<pre>{''.join(rows)}</pre>"


def table(headers: list[str], rows: list[list[str]]) -> str:
    """Cells must already be HTML."""
    head = "".join(f"<th>{escape(header)}</th>" for header in headers)
    body = "".join(f"<tr>{''.join(f'<td>{cell}</td>' for cell in row)}</tr>" for row in rows)
    return f'<div class="scroll"><table><tr>{head}</tr>{body}</table></div>'


def _files(title: str, files: dict[str, str], is_open: bool = False) -> str:
    shown = "".join(
        f"<h4>{escape(path)}</h4>{code_block(text)}" for path, text in files.items() if text
    )
    state = " open" if is_open else ""
    return f"<details{state}><summary>{escape(title)}</summary>{shown}</details>"


def review_page(tasks: dict[str, Task]) -> str:
    """Everything the owner needs to judge each task, in one page."""
    rows, articles = [], []
    for task in tasks.values():
        info = task.info
        rows.append([
            f'<a href="#{escape(info.id)}">{escape(info.id)}</a>', escape(info.title),
            escape(info.difficulty), escape(info.bug_type), escape(info.review_status),
        ])  # fmt: skip
        code = {p: t for p, t in task.project.items() if not p.startswith("tests/")}
        visible = {p: t for p, t in task.project.items() if p.startswith("tests/")}
        articles.append(
            f'<article id="{escape(info.id)}"><h2>{escape(info.id)}</h2>'
            f"<p>{escape(info.title)}</p>"
            f'<p><span class="tag">{escape(info.difficulty)}</span> '
            f'<span class="tag">{escape(info.bug_type)}</span> '
            f'<span class="tag">{escape(info.review_status)}</span></p>'
            f"<h3>Issue (what the agent is told)</h3>{text_block(task.issue)}"
            f"<h3>Bug and fix</h3>{diff_block(task.solution)}"
            f"{_files('Hidden tests', task.hidden_tests, is_open=True)}"
            f"{_files('Visible tests', visible)}"
            f"{_files('Project with the bug', code)}</article>"
        )
    todo = sum(task.info.review_status != "approved" for task in tasks.values())
    return (
        f"<h1>Task review</h1><p>{todo} of {len(tasks)} tasks still need a human check.</p>"
        "<p>For each task, ask: Can the expected behaviour be worked out from the issue and the "
        "code? Does the issue avoid naming the cause? Would the hidden tests accept a different "
        "correct fix? If so, set <code>review_status</code> to <code>approved</code> in "
        "its <code>task.json</code>.</p>"
        + table(["Task", "Title", "Difficulty", "Bug type", "Status"], rows)
        + "".join(articles)
    )
