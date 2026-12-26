"""Pytest plugin that reports each test's outcome on its own channel.

The exit code of pytest is not evidence: `os._exit(0)` in the project makes it 0 without
running anything. The host therefore only believes a report that arrives here, marked with
a random nonce that it sent on stdin and that is read before any project code is imported.
"""

import json
import os
import sys

import pytest

NONCE = sys.stdin.readline().strip()
CHANNEL = 3  # opened by run_tests.sh and never captured by pytest

cases = {}
exceptions = {}


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    if call.excinfo is not None:
        exceptions[item.nodeid] = call.excinfo.typename
    return (yield)


def pytest_collectreport(report):
    if report.failed:
        cases[report.nodeid] = {"outcome": "failed", "phase": "collect"}


def pytest_runtest_logreport(report):
    known = cases.get(report.nodeid)
    if report.failed:
        exception = exceptions.get(report.nodeid, "")
        cases[report.nodeid] = {
            "outcome": "failed",
            "phase": report.when,
            "exception": exception,
        }
    elif report.skipped:
        cases[report.nodeid] = {"outcome": "skipped", "phase": report.when}
    elif report.when == "call" and known is None:
        cases[report.nodeid] = {"outcome": "passed", "phase": "call"}


def pytest_sessionfinish(session):
    rows = [{"test_id": test_id, **case} for test_id, case in cases.items()]
    line = f"\nPATCHGYM {NONCE} {json.dumps(rows)}\n"
    data = line.encode()
    while data:
        data = data[os.write(CHANNEL, data) :]
