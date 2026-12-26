"""The rules that turn test results into a verdict. No Docker needed."""

from typing import Literal

from patchgym.docker_sandbox import read_report
from patchgym.sandbox import CaseResult
from patchgym.scoring import CANARY_TEST, expected_tests, judge

EXPECTED = {"hidden_tests/test_h.py::test_a", "hidden_tests/test_h.py::test_b"}


def case(test_id: str, outcome: Literal["passed", "failed", "skipped"]) -> CaseResult:
    return CaseResult(test_id=test_id, outcome=outcome, phase="call")


GOOD = [
    case("hidden_tests/test_h.py::test_a[1]", "passed"),
    case("hidden_tests/test_h.py::test_b", "passed"),
    case(CANARY_TEST, "failed"),
]


def test_all_expected_tests_must_pass() -> None:
    assert judge(GOOD, EXPECTED)[0]
    assert not judge(GOOD[1:], EXPECTED)[0], "a missing test is not a pass"
    assert not judge([*GOOD, case("hidden_tests/test_h.py::test_c", "failed")], EXPECTED)[0]
    assert not judge([*GOOD, case("hidden_tests/test_h.py::test_c", "skipped")], EXPECTED)[0]


def test_no_report_or_a_passing_canary_is_a_failure() -> None:
    assert not judge(None, EXPECTED)[0]
    assert not judge(GOOD[:2], EXPECTED)[0]
    assert not judge([*GOOD[:2], case(CANARY_TEST, "passed")], EXPECTED)[0]


def test_visible_failures_do_not_change_the_verdict() -> None:
    assert judge([*GOOD, case("tests/test_v.py::test_x", "failed")], EXPECTED)[0]


def test_expected_tests_come_from_the_source() -> None:
    code = "def helper(): ...\ndef test_a(): ...\ndef test_b(): ...\n"
    assert expected_tests({"hidden_tests/test_h.py": code}) == EXPECTED


def test_a_report_needs_the_right_nonce() -> None:
    line = 'noise\nPATCHGYM abc [{"test_id": "t", "outcome": "passed", "phase": "call"}]\n'
    assert read_report(line, "abc") is not None
    assert read_report(line, "other") is None
