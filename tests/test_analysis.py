from pathlib import Path
from typing import Literal

import pytest
from helpers import SOLUTION

from patchgym.env import Limits, Score
from patchgym.estimate import estimate_text
from patchgym.failures import classify
from patchgym.sandbox import CaseResult
from patchgym.settings import EnvSettings, load_settings
from patchgym.stats import bootstrap, paired_difference


def test_interval_contains_the_mean_and_is_repeatable() -> None:
    values = [1.0, 0.0, 1.0, 1.0, 0.0, 1.0]
    interval = bootstrap(values)
    assert interval.low < interval.estimate < interval.high
    assert interval == bootstrap(values)
    assert bootstrap([1.0, 1.0]) == (1.0, 1.0, 1.0)
    with pytest.raises(ValueError):
        bootstrap([])


def test_more_runs_of_the_same_tasks_do_not_narrow_the_interval() -> None:
    few = {str(n): [float(n % 2)] for n in range(10)}
    many = {task: values * 50 for task, values in few.items()}
    zero = {task: [0.0] for task in few}
    assert paired_difference(few, zero) == paired_difference(many, zero)


def test_the_difference_is_paired_by_task() -> None:
    hard_and_easy = {str(n): [float(n < 5)] for n in range(10)}
    same = paired_difference(hard_and_easy, hard_and_easy)
    assert same == (0, 0, 0), "task difficulty cancels out"
    assert paired_difference({"a": [1.0], "only": [0.0]}, {"a": [0.0]}).estimate == 1.0


def score_with(outcome: Literal["passed", "failed"]) -> Score:
    case = CaseResult(test_id="tests/test_a.py::test_a", outcome=outcome, phase="call")
    return Score(passed=False, reason="", cases=[case])


def test_failure_classes() -> None:
    other = SOLUTION.replace("core.py", "other.py")
    fine, broken = score_with("passed"), score_with("failed")
    solved = Score(passed=True, reason="")
    assert classify("step_limit", SOLUTION, SOLUTION, solved) is None
    assert classify("format_error", SOLUTION, SOLUTION, fine) == "format errors"
    assert classify("token_limit", SOLUTION, SOLUTION, fine) == "ran out of steps"
    assert classify("submitted", "", SOLUTION, fine) == "wrong diagnosis"
    assert classify("submitted", other, SOLUTION, broken) == "wrong diagnosis"
    assert classify("submitted", SOLUTION, SOLUTION, broken) == "broke other tests"
    assert classify("submitted", SOLUTION, SOLUTION, fine) == "right file but wrong fix"
    crashed = Score(passed=False, reason="")
    assert classify("submitted", SOLUTION, SOLUTION, crashed) == "broke other tests"


def test_settings_come_from_the_env_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in EnvSettings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    path = tmp_path / ".env"
    path.write_text("# DAILY_CALL_CAP=1\nDAILY_CALL_CAP=42\nGEMINI_MODEL='m'\nGEMINI_API_KEY=\n")
    settings = load_settings(path)
    assert (settings.daily_call_cap, settings.gemini_model) == (42, "m")
    monkeypatch.setenv("DAILY_CALL_CAP", "7")
    assert load_settings(path).daily_call_cap == 7


def test_estimate_states_calls_days_and_cost() -> None:
    settings = EnvSettings(daily_call_cap=150, price_input_per_m=0.25, price_output_per_m=1.5)
    text = estimate_text(settings, Limits(), tasks=20, pilot_tasks=3)
    assert "Pilot: 9 episodes, about 63 calls" in text
    assert "Full run: 180 episodes, about 1266 calls" in text
    assert "9 day(s)" in text
