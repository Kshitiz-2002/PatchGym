import pytest
from helpers import make_env

from patchgym.actions import ALL_ACTIONS, ActionError, parse_action
from patchgym.env import Limits

FIX = {
    "name": "edit_file",
    "path": "calc/core.py",
    "old": "return a - b",
    "new": "return a + b",
}


def test_solving_a_task_gives_reward_one() -> None:
    env = make_env()
    first = env.reset("calc")
    assert "Adding two numbers" in first.text and "calc/core.py" in first.text
    _, reward, done, info = env.step(FIX)
    assert (reward, done, info["error"]) == (0.0, False, False)
    _, reward, done, info = env.step({"name": "submit"})
    assert (reward, done, info["stop_reason"]) == (1.0, True, "submitted")


def test_submitting_without_a_fix_gives_zero() -> None:
    env = make_env()
    env.reset("calc")
    assert env.step({"name": "submit"})[1] == 0.0


@pytest.mark.parametrize(
    "action",
    [
        {"name": "delete_everything"},
        {"name": "read_file"},
        {"name": "read_file", "path": "calc/core.py", "start": 0},
        {"name": "read_file", "path": "../../etc/passwd"},
        {"name": "submit", "extra": 1},
        {},
        "submit",
    ],
)
def test_a_bad_action_returns_an_error_and_uses_a_step(action: object) -> None:
    env = make_env()
    env.reset("calc")
    observation, reward, done, info = env.step(action)  # type: ignore[arg-type]
    assert observation.text.startswith("Error: ")
    assert observation.steps_left == env.limits.max_steps - 1
    assert (reward, done, info["error"]) == (0.0, False, True)


def test_step_limit_scores_the_work_done_so_far() -> None:
    env = make_env(limits=Limits(max_steps=2))
    env.reset("calc")
    env.step(FIX)
    observation, reward, done, info = env.step({"name": "list_files"})
    assert (reward, done, info["stop_reason"]) == (1.0, True, "step_limit")
    assert "calc/core.py" in observation.text


def test_token_limit() -> None:
    env = make_env(limits=Limits(max_tokens=100))
    env.reset("calc")
    env.charge(100)
    _, _, done, info = env.step(FIX)
    assert done and info["stop_reason"] == "token_limit"
    assert env.workspace.diff() == "", "an action after the limit must not run"


def test_time_limit_ignores_time_spent_waiting_for_quota() -> None:
    now = [0.0]
    env = make_env(limits=Limits(max_seconds=10), clock=lambda: now[0])
    env.reset("calc")
    now[0] = 50
    env.charge(0, waited_seconds=45)
    assert env.step({"name": "list_files"})[2] is False
    now[0] = 56
    assert env.step({"name": "list_files"})[3]["stop_reason"] == "time_limit"


def test_an_action_can_be_removed() -> None:
    env = make_env(allowed_actions=tuple(a for a in ALL_ACTIONS if a != "run_tests"))
    env.reset("calc")
    observation, *_ = env.step({"name": "run_tests"})
    assert "not available" in observation.text


def test_the_sandbox_is_closed_and_the_episode_cannot_continue() -> None:
    env = make_env()
    env.reset("calc")
    sandbox = env.sandbox
    env.step({"name": "submit"})
    assert sandbox is not None and sandbox.closed  # type: ignore[attr-defined]
    with pytest.raises(RuntimeError, match="episode is over"):
        env.step({"name": "submit"})


def test_errors_name_the_missing_field() -> None:
    with pytest.raises(ActionError, match=r"read_file\.path: Field required"):
        parse_action({"name": "read_file"})
