"""Static HTML pages: the task review page, the results index and the episode replays.

Everything that comes from a model, a task or a test run goes through `escape`, and the pages
carry a policy that forbids scripts altogether. Model output is only ever shown as text.
"""

import json
from html import escape
from pathlib import Path
from typing import Any

from patchgym.failures import FAILURE_CLASSES
from patchgym.report import (
    COMPARISON_HEADERS,
    FAKE_WARNING,
    SUMMARY_HEADERS,
    comparison_rows,
    failure_rows,
    reading_note,
    summary_rows,
)
from patchgym.runner import EpisodeResult, Manifest, load_run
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


def _text_table(headers: list[str], rows: list[list[str]]) -> str:
    return table(headers, [[escape(cell) for cell in row] for row in rows])


def results_index(manifest: Manifest, results: list[EpisodeResult]) -> str:
    warning = f'<p class="fake">{escape(FAKE_WARNING)}</p>' if manifest.fake else ""
    rows = [
        [
            f'<a href="episodes/{escape(_key(result))}.html#step-1">{escape(result.task)}</a>',
            escape(result.system),
            str(result.repeat),
            escape(result.difficulty),
            "solved" if result.reward else escape(result.failure or ""),
            escape(result.stop_reason),
            str(result.steps),
            f"{result.input_tokens + result.output_tokens:,}",
        ]
        for result in results
    ]
    headers = ["Task", "System", "Run", "Difficulty", "Result", "Stopped by", "Steps", "Tokens"]
    return (
        f"<h1>Run {escape(manifest.name)}</h1>{warning}"
        f"<p>Model {escape(manifest.model)}, commit {escape(manifest.commit[:10])}, "
        f"{len(results)} of {len(manifest.episodes())} episodes.</p>"
        f"<h2>Success and effort</h2><p>Averages per episode.</p>"
        f"{_text_table(SUMMARY_HEADERS, summary_rows(manifest, results))}"
        f"<h2>Comparisons</h2>{_text_table(COMPARISON_HEADERS, comparison_rows(results))}"
        f"<p>{escape(reading_note(manifest))}</p>"
        f"<h2>Failures</h2>"
        f"{_text_table(['System', *FAILURE_CLASSES], failure_rows(manifest, results))}"
        f"<h2>Episodes</h2><p>Open one to replay it step by step.</p>{table(headers, rows)}"
    )


def _key(result: EpisodeResult) -> str:
    return f"{result.task}__{result.system}__r{result.repeat}"


def replay_page(result: EpisodeResult, events: list[dict[str, Any]]) -> str:
    """One section per event. Links with #step-n move through them, without any script."""
    shown = [event for event in events if event["kind"] != "start"]
    last = len(shown) + 1
    sections = []
    for number, event in enumerate(shown, start=1):
        sections.append(_step(number, last, _event_title(event), _event_body(event)))
    verdict = (
        f"<p>{escape(result.score.reason)}</p><h3>Diff</h3>{diff_block(result.diff)}"
        f"<h3>Scoring output</h3>{text_block(result.score.output)}"
    )
    sections.append(_step(last, last, f"Scored: reward {result.reward:.0f}", verdict))
    warning = f'<p class="fake">{escape(FAKE_WARNING)}</p>' if result.fake else ""
    return (
        f'<div id="all"><p><a href="../index.html">All episodes</a> · '
        f'<a href="#step-1">Step by step</a> · <a href="#all">Show everything</a></p>{warning}'
        f"<h1>{escape(result.task)}</h1><p>{escape(result.system)}, run {result.repeat}. "
        f"{'Solved' if result.reward else escape(result.failure or '')}, stopped by "
        f"{escape(result.stop_reason)}.</p>{''.join(sections)}</div>"
    )


def _step(number: int, last: int, title: str, body: str) -> str:
    back = f'<a href="#step-{number - 1}">Previous</a>' if number > 1 else ""
    forward = f'<a href="#step-{number + 1}">Next</a>' if number < last else ""
    return (
        f'<section class="step" id="step-{number}"><nav>{back}{forward}</nav>'
        f"<h2>{number} of {last}: {escape(title)}</h2>{body}</section>"
    )


def _event_title(event: dict[str, Any]) -> str:
    match event["kind"]:
        case "prompt":
            return "Prompt"
        case "reply":
            return "Model reply with a format error" if event["format_error"] else "Model reply"
        case "step":
            return f"Action {event['action']['name']}" + (" (error)" if event["error"] else "")
        case _:
            return "Episode stopped"


def _event_body(event: dict[str, Any]) -> str:
    match event["kind"]:
        case "prompt":
            return "".join(
                f"<h3>{escape(message['role'])}</h3>{text_block(message['text'])}"
                for message in event["messages"]
            )
        case "reply":
            problem = event["format_error"]
            note = f"<p>Problem: {escape(problem)}</p>" if problem else ""
            return (
                f"<p>{event['input_tokens']:,} input and {event['output_tokens']:,} output "
                f"tokens, {event['latency_seconds']:.1f} s</p>{note}{text_block(event['text'])}"
            )
        case "step":
            fields = "".join(
                f"<h3>{escape(name)}</h3>{text_block(str(value))}"
                for name, value in event["action"].items()
                if name != "name" and value is not None
            )
            return f"{fields}<h3>Result</h3>{text_block(event['observation'])}"
        case _:
            return text_block(event["observation"])


def write_results_pages(run_folder: Path, out: Path) -> None:
    manifest, results = load_run(run_folder)
    write_page(out / "index.html", f"Run {manifest.name}", results_index(manifest, results))
    for result in results:
        log = run_folder / "episodes" / _key(result) / result.attempt
        events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        write_page(
            out / "episodes" / f"{_key(result)}.html", result.task, replay_page(result, events)
        )
