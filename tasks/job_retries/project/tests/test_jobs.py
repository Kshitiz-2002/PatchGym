import pytest

from jobs.job import Job
from jobs.runner import Runner


class Time:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def time():
    return Time()


@pytest.fixture
def runner(time):
    return Runner(lambda: time.now, time.sleep)


def failing(times):
    """An action that fails this many times and then works."""
    left = [times]

    def action():
        if left[0]:
            left[0] -= 1
            raise RuntimeError("no connection")

    return action


def test_everything_works(runner):
    runner.add(Job("download", failing(0)))
    runner.add(Job("convert", failing(0), needs=["download"]))
    assert runner.run() == "download: done\nconvert: done"


def test_a_single_job_is_retried(runner, time):
    runner.add(Job("download", failing(2), max_attempts=3))
    assert runner.run() == "download: done (3 attempts)"
    assert time.sleeps == [10, 20]


def test_jobs_after_a_failure_are_skipped(runner):
    runner.add(Job("download", failing(1)))
    runner.add(Job("convert", failing(0), needs=["download"]))
    runner.add(Job("report", failing(0), needs=["convert"]))
    assert runner.run() == "download: failed\nconvert: skipped\nreport: skipped"


def test_unknown_job(runner):
    with pytest.raises(ValueError):
        runner.add(Job("convert", failing(0), needs=["download"]))
