import json
from typing import Any

from helpers import make_env

from patchgym.env import Limits, PatchGymEnv, StepResult
from patchgym.providers.fake import FakeProvider
from patchgym.systems import SYSTEMS, run_system
from patchgym.systems.session import Session

EDIT = {"path": "calc/core.py", "old": "return a - b", "new": "return a + b"}


def turn(name: str, **fields: Any) -> str:
    return json.dumps({"thought": "t", "action": {"name": name, **fields}})


def play(
    system: str, script: list[str], **limits: Any
) -> tuple[StepResult, FakeProvider, list[dict[str, Any]], PatchGymEnv]:
    env = make_env(allowed_actions=SYSTEMS[system], limits=Limits(**limits))
    provider, log = FakeProvider(script), []  # type: ignore[var-annotated]
    result = run_system(system, Session(env, provider, log.append), "calc")
    return result, provider, log, env


def test_one_shot_solves_with_one_call() -> None:
    result, provider, _, _ = play("one_shot", [json.dumps({"edits": [EDIT]})])
    assert result[1] == 1.0
    assert len(provider.seen) == 1
    request = provider.seen[0][1].text
    assert "Adding two numbers" in request and "return a - b" in request
    assert "hidden" not in request.lower()


def test_one_shot_skips_edits_that_do_not_apply() -> None:
    bad = {**EDIT, "old": "nowhere"}
    result, _, log, _ = play("one_shot", [json.dumps({"edits": [bad, EDIT]})])
    assert result[1] == 1.0
    assert [event["error"] for event in log if event["kind"] == "step"] == [True, False, False]


def test_agent_sees_the_result_of_each_action() -> None:
    script = [
        turn("read_file", path="calc/core.py"),
        turn("edit_file", **EDIT),
        turn("run_tests"),
        turn("submit"),
    ]
    result, provider, _, env = play("agent", script)
    assert (result[1], result[3]["stop_reason"], env.steps) == (1.0, "submitted", 4)
    assert "return a - b" in provider.seen[1][-1].text
    assert "1 passed" in provider.seen[3][-1].text


def test_the_ablation_differs_only_in_run_tests() -> None:
    _, with_tests, _, _ = play("agent", [turn("submit")])
    result, without, _, _ = play("agent_no_tests", [turn("run_tests"), turn("submit")])
    prompt = with_tests.seen[0][0].text
    without_lines = [line for line in prompt.splitlines() if "run_tests" not in line]
    assert without.seen[0][0].text.splitlines() == without_lines
    assert with_tests.seen[0][1] == without.seen[0][1]
    assert "not available" in without.seen[1][-1].text
    assert result[3]["stop_reason"] == "submitted"


def test_the_retry_rule_is_the_same_for_every_system() -> None:
    good = {"one_shot": json.dumps({"edits": [EDIT]}), "agent": turn("submit")}
    good["agent_no_tests"] = good["agent"]
    for system in SYSTEMS:
        result, provider, log, _ = play(system, ["no json", '{"x": 1}', good[system]])
        assert result[3]["stop_reason"] == "submitted"
        assert "could not be used" in provider.seen[1][-1].text
        assert sum(bool(event.get("format_error")) for event in log) == 2

        result, provider, _, _ = play(system, ["no json"] * 5)
        assert result[3]["stop_reason"] == "format_error"
        assert len(provider.seen) == 3


def test_work_done_before_a_format_error_or_limit_is_scored() -> None:
    result, *_ = play("agent", [turn("edit_file", **EDIT), "", "", ""])
    assert (result[1], result[3]["stop_reason"]) == (1.0, "format_error")
    result, *_ = play("agent", [turn("edit_file", **EDIT), turn("list_files")], max_steps=2)
    assert (result[1], result[3]["stop_reason"]) == (1.0, "step_limit")


def test_token_limit_stops_retries() -> None:
    result, provider, _, _ = play("agent", ["no json"] * 3, max_tokens=10)
    assert result[3]["stop_reason"] == "token_limit"
    assert len(provider.seen) == 1


def test_every_reply_is_logged_in_full() -> None:
    _, _, log, _ = play("agent", [turn("submit")])
    reply = next(event for event in log if event["kind"] == "reply")
    assert reply["raw"]["text"] == turn("submit")
    assert {"input_tokens", "output_tokens", "latency_seconds"} <= reply.keys()
