import json
from pathlib import Path
from typing import Any

import pytest
from helpers import fake_score, make_task

from patchgym.demo import BEHAVIOURS, demo_script
from patchgym.env import Limits
from patchgym.freeze import FreezeError, fingerprint
from patchgym.pages import write_results_pages
from patchgym.providers.base import Message, Provider, Reply, RunPaused
from patchgym.providers.fake import FakeProvider
from patchgym.report import make_report
from patchgym.runner import Episode, Manifest, Runner, load_run
from patchgym.sandbox import FakeSandbox
from patchgym.systems import SYSTEMS

TASKS = {name: make_task(name) for name in ("one", "two")}


def make_manifest(**changes: Any) -> Manifest:
    values: dict[str, Any] = {
        "name": "fake-test", "fake": True, "model": "fake", "temperature": 1.0,
        "max_output_tokens": 100, "limits": Limits(max_steps=5), "price_input_per_m": 1,
        "price_output_per_m": 2, "tasks": list(TASKS), "systems": list(SYSTEMS), "repeats": 2,
        "commit": "abc", "uncommitted_changes": "", "fingerprint": "f", "image": "i",
        "created_at": "now",
    }  # fmt: skip
    return Manifest(**{**values, **changes})


def scripted(episode: Episode) -> Provider:
    number = list(TASKS).index(episode.task) + episode.repeat
    return FakeProvider(demo_script(TASKS[episode.task], episode.system, number, 5))


def make_runner(folder: Path, make_provider: Any = scripted, **options: Any) -> Runner:
    defaults: dict[str, Any] = {
        "make_sandbox": FakeSandbox, "score": fake_score, "check": lambda manifest: None,
    }  # fmt: skip
    return Runner(folder, make_manifest(), TASKS, make_provider, **{**defaults, **options})


def quiet(_: str) -> None: ...


def test_a_full_run_and_its_report(tmp_path: Path) -> None:
    assert make_runner(tmp_path).run(say=quiet)
    manifest, results = load_run(tmp_path)
    assert len(results) == 2 * 3 * 2
    assert all(result.fake and result.finished_at for result in results)
    text = make_report(manifest, results)
    assert "FAKE DATA" in text and "12 of 12 episodes" in text
    assert "only show large differences" in text


def test_a_paused_run_continues_and_keeps_what_exists(tmp_path: Path) -> None:
    class Interrupted(FakeProvider):
        def complete(self, messages: list[Message]) -> Reply:
            if len(self.seen) == 1:
                raise RunPaused("cap reached")
            return super().complete(messages)

    def flaky(episode: Episode) -> Provider:
        provider = scripted(episode)
        if episode.system == "agent":
            return Interrupted(provider.script)  # type: ignore[attr-defined]
        return provider

    messages: list[str] = []
    assert not make_runner(tmp_path, flaky).run(say=messages.append)
    assert any("Paused: cap reached" in message for message in messages)
    done = tmp_path / "episodes" / "one__one_shot__r1" / "result.json"
    before = done.read_bytes(), done.stat().st_mtime_ns
    interrupted = tmp_path / "episodes" / "one__agent__r1"
    assert not (interrupted / "result.json").exists()
    kept = (interrupted / "attempt-1.jsonl").read_text()
    assert '"kind": "reply"' in kept, "replies of the interrupted attempt are saved"

    assert make_runner(tmp_path).run(say=quiet)
    assert (done.read_bytes(), done.stat().st_mtime_ns) == before
    assert (interrupted / "attempt-1.jsonl").read_text() == kept
    assert json.loads((interrupted / "result.json").read_text())["attempt"] == "attempt-2.jsonl"
    assert make_runner(tmp_path).missing() == []


def test_an_existing_result_is_never_overwritten(tmp_path: Path) -> None:
    runner = make_runner(tmp_path)
    episode = Episode(task="one", system="one_shot", repeat=1)
    runner.play(episode)
    with pytest.raises(FileExistsError):
        runner.play(episode)


def test_a_change_during_the_run_stops_it(tmp_path: Path) -> None:
    checks = []

    def check(_: Manifest) -> None:
        checks.append(1)
        if len(checks) == 3:
            raise FreezeError("changed")

    with pytest.raises(FreezeError):
        make_runner(tmp_path, check=check).run(say=quiet)
    assert len(load_run(tmp_path)[1]) == 2


def test_a_run_cannot_continue_with_other_settings(tmp_path: Path) -> None:
    make_runner(tmp_path)
    with pytest.raises(FreezeError, match="other settings"):
        Runner(tmp_path, make_manifest(temperature=0.0), TASKS, scripted)


def test_fingerprint_sees_every_change(tmp_path: Path) -> None:
    for name in ("src", "docker", "tasks"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "file").write_bytes(b"a\n")
    (tmp_path / "pyproject.toml").write_bytes(b"")
    before = fingerprint(tmp_path)
    (tmp_path / "tasks" / "file").write_bytes(b"a\r\n")
    assert fingerprint(tmp_path) == before, "line endings do not count"
    (tmp_path / "tasks" / "file").write_bytes(b"b\n")
    changed = fingerprint(tmp_path)
    assert changed != before
    (tmp_path / "src" / "new").write_bytes(b"")
    assert fingerprint(tmp_path) != changed


def test_replay_pages_show_model_output_as_text(tmp_path: Path) -> None:
    evil = "<script>alert(1)</script><img src=x onerror=alert(2)>"
    runner = make_runner(tmp_path / "run", lambda episode: FakeProvider([evil] * 3))
    runner.play(Episode(task="one", system="agent", repeat=1))
    write_results_pages(tmp_path / "run", tmp_path / "site")
    pages = [path.read_text(encoding="utf-8") for path in (tmp_path / "site").rglob("*.html")]
    assert len(pages) == 2
    for html in pages:
        assert "<script" not in html and "<img" not in html
        assert "FAKE DATA" in html
    assert any("&lt;script&gt;alert(1)" in html for html in pages)


def test_demo_scripts_treat_all_systems_alike(tmp_path: Path) -> None:
    task = TASKS["one"]
    for number, behaviour in enumerate(BEHAVIOURS):
        for system in SYSTEMS:
            script = demo_script(task, system, number, 5)
            assert behaviour in script[0] or behaviour == "format"
