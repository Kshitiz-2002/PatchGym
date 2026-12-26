"""What all systems share: asking the model, the retry rule, acting, and logging."""

import json
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from patchgym.actions import Action, describe_errors
from patchgym.env import Observation, PatchGymEnv, StepResult
from patchgym.prompts import format_problem
from patchgym.providers.base import Message, Provider

# A reply that does not match the format is sent back this often, per model turn.
FORMAT_RETRIES = 2

T = TypeVar("T", bound=BaseModel)
Log = Callable[[dict[str, Any]], None]


class Session:
    """One episode's connection between a system, the environment and the model."""

    def __init__(self, env: PatchGymEnv, provider: Provider, log: Log) -> None:
        self.env = env
        self.provider = provider
        self.log = log

    def start(self, task_id: str) -> Observation:
        observation = self.env.reset(task_id)
        self.log({"kind": "start", "task": task_id, "observation": observation.text})
        return observation

    def ask(self, messages: list[Message], reply_type: type[T]) -> T | None:
        """Get a valid reply, or None if the format stays wrong or a limit is reached.

        The conversation in `messages` is extended with everything that was said.
        """
        for attempt in range(1 + FORMAT_RETRIES):
            reply = self.provider.complete(messages)
            self.env.charge(reply.input_tokens + reply.output_tokens, reply.waited_seconds)
            messages.append(Message(role="assistant", text=reply.text or "(empty reply)"))
            problem, parsed = "", None
            try:
                parsed = reply_type.model_validate(json.loads(reply.text))
            except json.JSONDecodeError as error:
                problem = f"not valid JSON ({error})"
            except ValidationError as error:
                problem = describe_errors(error)
            self.log({
                "kind": "reply", "attempt": attempt, "format_error": problem,
                **reply.model_dump(),
            })  # fmt: skip
            if parsed is not None:
                return parsed
            messages.append(Message(role="user", text=format_problem(problem)))
            if self.env.limit_reached():
                return None
        return None

    def act(self, action: Action) -> StepResult:
        result = self.env.step(action)
        observation, reward, done, info = result
        self.log({
            "kind": "step", "action": action.model_dump(), "observation": observation.text,
            "error": info["error"], "reward": reward, "done": done,
        })  # fmt: skip
        return result

    def give_up(self) -> StepResult:
        """End the episode after `ask` returned None. Work done so far is scored."""
        result = self.env.stop(self.env.limit_reached() or "format_error")
        self.log({"kind": "stop", "observation": result[0].text, "reward": result[1]})
        return result
