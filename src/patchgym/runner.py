"""Plays all episodes of a run. A run can stop at any time and later fill the gaps.

results/<run>/run.json                                      what was frozen, written once
results/<run>/episodes/<task>__<system>__r<n>/attempt-1.jsonl   everything that happened
results/<run>/episodes/<task>__<system>__r<n>/result.json       written once, at the end

An attempt without a result was interrupted. It is kept, and the episode is played again.
"""

import json
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from patchgym.docker_sandbox import DockerSandbox, SandboxError, image_id
from patchgym.env import Limits, PatchGymEnv, Score
from patchgym.failures import classify
from patchgym.freeze import FreezeError, current_commit, fingerprint, uncommitted_changes
from patchgym.providers.base import Provider, RunPaused
from patchgym.sandbox import Sandbox
from patchgym.scoring import score
from patchgym.systems import SYSTEMS, run_system
from patchgym.systems.session import FORMAT_RETRIES, Session
from patchgym.tasks import REPO_ROOT, Difficulty, Task

RESULTS_DIR = REPO_ROOT / "results"


class Episode(BaseModel):
    task: str
    system: str
    repeat: int

    @property
    def key(self) -> str:
        return f"{self.task}__{self.system}__r{self.repeat}"


class Manifest(BaseModel):
    """What a run was made with. Saved before the first episode and never changed."""

    name: str
    fake: bool
    model: str
    temperature: float
    max_output_tokens: int
    limits: Limits
    format_retries: int = FORMAT_RETRIES
    price_input_per_m: float
    price_output_per_m: float
    tasks: list[str]
    systems: list[str]
    repeats: int
    commit: str
    uncommitted_changes: str
    fingerprint: str
    image: str
    created_at: str

    def episodes(self) -> list[Episode]:
        """Whole rounds first, so that an unfinished run is still balanced."""
        return [
            Episode(task=task, system=system, repeat=repeat)
            for repeat in range(1, self.repeats + 1)
            for task in self.tasks
            for system in self.systems
        ]


class EpisodeResult(BaseModel):
    task: str
    system: str
    repeat: int
    difficulty: Difficulty
    fake: bool
    attempt: str
    reward: float
    stop_reason: str
    failure: str | None
    steps: int
    calls: int  # answered model calls
    format_errors: int
    input_tokens: int
    output_tokens: int
    latency_seconds: float  # model time only
    diff: str
    score: Score
    started_at: str
    finished_at: str


MakeProvider = Callable[[Episode], Provider]


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def write_once(path: Path, text: str) -> None:
    """Create a file. Fails if it exists: results are never overwritten."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as file:
        file.write(text)


def new_manifest(
    name: str, fake: bool, model: str, tasks: list[str], repeats: int, **options: Any
) -> Manifest:
    changes = uncommitted_changes()
    if changes and not fake:
        raise FreezeError(f"Commit code, prompts and tasks before a real run:\n{changes}")
    return Manifest(
        name=name, fake=fake, model=model, tasks=tasks, systems=list(SYSTEMS), repeats=repeats,
        commit=current_commit(), uncommitted_changes=changes, fingerprint=fingerprint(),
        image=image_id(), created_at=now(), **options,
    )  # fmt: skip


def check_frozen(manifest: Manifest) -> None:
    if fingerprint() != manifest.fingerprint:
        raise FreezeError(
            f"Code, prompts or tasks have changed since run {manifest.name!r} began "
            f"(commit {manifest.commit[:10]}). Restore them, or start a run with a new name"
        )
    if image_id() != manifest.image:
        raise FreezeError(f"The sandbox image has changed since run {manifest.name!r} began")


class Runner:
    def __init__(
        self,
        folder: Path,
        manifest: Manifest,
        tasks: dict[str, Task],
        make_provider: MakeProvider,
        make_sandbox: Callable[[], Sandbox] = DockerSandbox,
        score: Callable[[Task, str], Score] = score,
        check: Callable[[Manifest], None] = check_frozen,
    ) -> None:
        self.folder = folder
        self.tasks = tasks
        self.make_provider = make_provider
        self.make_sandbox = make_sandbox
        self.score = score
        self.check = check
        saved = folder / "run.json"
        if not saved.exists():
            write_once(saved, manifest.model_dump_json(indent=2) + "\n")
        self.manifest = Manifest.model_validate_json(saved.read_text(encoding="utf-8"))
        ignored = {"created_at", "commit", "uncommitted_changes", "fingerprint", "image"}
        if self.manifest.model_dump(exclude=ignored) != manifest.model_dump(exclude=ignored):
            raise FreezeError(f"Run {manifest.name!r} exists with other settings. Use a new name")

    def missing(self) -> list[Episode]:
        return [
            episode
            for episode in self.manifest.episodes()
            if not (self._folder(episode) / "result.json").exists()
        ]

    def run(self, workers: int = 1, say: Callable[[str], None] = print) -> bool:
        """Play what is missing. True if the run is complete, False if it had to pause."""
        todo = self.missing()
        total = len(self.manifest.episodes())
        say(f"{total - len(todo)} of {total} episodes exist, {len(todo)} to play")
        stopped = threading.Event()

        def play(episode: Episode) -> EpisodeResult | None:
            """After one episode raised, the waiting ones are not started any more."""
            if stopped.is_set():
                return None
            try:
                return self.play(episode)
            except BaseException:
                stopped.set()
                raise

        with ThreadPoolExecutor(workers) as pool:
            try:
                for result in filter(None, pool.map(play, todo)):
                    outcome = "solved" if result.reward else result.failure
                    say(f"{result.task} / {result.system} / run {result.repeat}: {outcome}")
            except (RunPaused, SandboxError) as problem:
                say(f"Paused: {problem}")
                say("Nothing is lost. The same command continues with the missing episodes.")
                return False
        return True

    def play(self, episode: Episode) -> EpisodeResult:
        self.check(self.manifest)
        provider = self.make_provider(episode)
        folder = self._folder(episode)
        attempt = f"attempt-{len(list(folder.glob('attempt-*.jsonl'))) + 1}.jsonl"
        write_once(folder / attempt, "")
        events: list[dict[str, Any]] = []

        def log(event: dict[str, Any]) -> None:
            event = {"at": now(), **event}
            events.append(event)
            with (folder / attempt).open("a", encoding="utf-8", newline="\n") as file:
                file.write(json.dumps(event) + "\n")

        env = PatchGymEnv(
            self.tasks,
            self.make_sandbox,
            self.score,
            self.manifest.limits,
            SYSTEMS[episode.system],
        )
        started = now()
        try:
            _, reward, _, info = run_system(
                episode.system, Session(env, provider, log), episode.task
            )
        finally:
            env.close()

        task = self.tasks[episode.task]
        diff = env.workspace.diff()
        replies = [event for event in events if event["kind"] == "reply"]
        result = EpisodeResult(
            **episode.model_dump(),
            difficulty=task.info.difficulty,
            fake=provider.is_fake,
            attempt=attempt,
            reward=reward,
            stop_reason=info["stop_reason"],
            failure=classify(info["stop_reason"], diff, task.solution, info["score"]),
            steps=env.steps,
            calls=len(replies),
            format_errors=sum(bool(reply["format_error"]) for reply in replies),
            input_tokens=sum(reply["input_tokens"] for reply in replies),
            output_tokens=sum(reply["output_tokens"] for reply in replies),
            latency_seconds=sum(reply["latency_seconds"] for reply in replies),
            diff=diff,
            score=info["score"],
            started_at=started,
            finished_at=now(),
        )
        write_once(folder / "result.json", result.model_dump_json(indent=2) + "\n")
        return result

    def _folder(self, episode: Episode) -> Path:
        return self.folder / "episodes" / episode.key


def load_run(folder: Path) -> tuple[Manifest, list[EpisodeResult]]:
    manifest = Manifest.model_validate_json((folder / "run.json").read_text(encoding="utf-8"))
    results = []
    for episode in manifest.episodes():
        path = folder / "episodes" / episode.key / "result.json"
        if path.exists():
            results.append(EpisodeResult.model_validate_json(path.read_text(encoding="utf-8")))
    return manifest, results
