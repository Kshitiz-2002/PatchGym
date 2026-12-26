"""The environment: reset(task_id) and step(action), in the style of Gymnasium."""

import time
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from patchgym.actions import (
    ALL_ACTIONS,
    Action,
    ActionError,
    EditFile,
    ListFiles,
    ReadFile,
    RunTests,
    Search,
    parse_action,
)
from patchgym.sandbox import CaseResult, Sandbox, trim_output
from patchgym.tasks import Task
from patchgym.workspace import Workspace


class Limits(BaseModel):
    """The same for every system. Tokens are input plus output, summed over the episode."""

    max_steps: int = 20
    max_tokens: int = 200_000
    max_seconds: float = 600


class Observation(BaseModel):
    text: str
    steps_left: int


class Score(BaseModel):
    """The verdict on a diff. `passed` alone decides the reward."""

    passed: bool
    reason: str
    cases: list[CaseResult] = []
    output: str = ""


StepResult = tuple[Observation, float, bool, dict[str, Any]]


class PatchGymEnv:
    def __init__(
        self,
        tasks: dict[str, Task],
        make_sandbox: Callable[[], Sandbox],
        score: Callable[[Task, str], Score],
        limits: Limits | None = None,
        allowed_actions: tuple[str, ...] = ALL_ACTIONS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.tasks = tasks
        self.make_sandbox = make_sandbox
        self.score = score
        self.limits = limits or Limits()
        self.allowed_actions = allowed_actions
        self.clock = clock
        self.sandbox: Sandbox | None = None
        self.done = True

    def reset(self, task_id: str) -> Observation:
        self.close()
        self.task = self.tasks[task_id]
        self.workspace = Workspace(self.task.project)
        self.sandbox = self.make_sandbox()
        self.steps = 0
        self.tokens = 0
        self.started = self.clock()
        self.done = False
        return self._observe(
            f"Issue:\n{self.task.issue}\nProject files:\n{self.workspace.list_files()}"
        )

    def step(self, action: Action | dict[str, Any]) -> StepResult:
        """Do one action. A bad action returns an error text and still uses up a step."""
        if self.done:
            raise RuntimeError("The episode is over. Call reset() first")
        if limit := self.limit_reached():
            return self.stop(limit)
        self.steps += 1
        error = False
        try:
            parsed = parse_action(action, self.allowed_actions)
            if parsed.name == "submit":
                return self.stop("submitted")
            text = self._run(parsed)
        except ActionError as problem:
            text, error = f"Error: {problem}", True
        if limit := self.limit_reached():
            return self.stop(limit, text)
        return self._observe(text), 0.0, False, {"error": error}

    def _run(self, action: Action) -> str:
        match action:
            case ListFiles():
                return self.workspace.list_files()
            case ReadFile(path=path, start=start, end=end):
                return self.workspace.read_file(path, start, end)
            case Search(text=text):
                return self.workspace.search(text)
            case EditFile(path=path, old=old, new=new):
                return self.workspace.edit_file(path, old, new)
            case RunTests():
                assert self.sandbox is not None
                report = self.sandbox.run_tests(self.workspace.files)
                note = "The test run hit its time limit.\n" if report.timed_out else ""
                return note + trim_output(report.output)
        raise AssertionError(f"Unhandled action {action}")

    def charge(self, tokens: int, waited_seconds: float = 0) -> None:
        """Count model usage. Time spent waiting for the API quota is not held against it."""
        self.tokens += tokens
        self.started += waited_seconds

    def limit_reached(self) -> str | None:
        if self.steps >= self.limits.max_steps:
            return "step_limit"
        if self.tokens >= self.limits.max_tokens:
            return "token_limit"
        if self.clock() - self.started >= self.limits.max_seconds:
            return "time_limit"
        return None

    def stop(self, reason: str, text: str = "") -> StepResult:
        """End the episode and score whatever work exists."""
        self.close()  # the agent's container is gone before the scoring one starts
        self.done = True
        score = self.score(self.task, self.workspace.diff())
        info = {"error": False, "stop_reason": reason, "score": score}
        ending = f"{text}\nEpisode over: {reason}".strip()
        return self._observe(ending), 1.0 if score.passed else 0.0, True, info

    def close(self) -> None:
        if self.sandbox is not None:
            self.sandbox.close()
            self.sandbox = None

    def _observe(self, text: str) -> Observation:
        return Observation(text=text, steps_left=self.limits.max_steps - self.steps)
