import pytest

from jobs.job import Job
from jobs.runner import Runner


class Night:
    def __init__(self):
        self.now = 0.0
        self.ran = []
        self.runner = Runner(lambda: self.now, self.sleep)

    def sleep(self, seconds):
        self.now += seconds

    def add(self, name, failures=0, needs=(), max_attempts=1):
        left = [failures]

        def action():
            self.ran.append(name)
            if left[0]:
                left[0] -= 1
                raise RuntimeError("no connection")

        self.runner.add(Job(name, action, list(needs), max_attempts))


@pytest.fixture
def night():
    return Night()


def test_jobs_run_after_a_successful_retry(night):
    night.add("download", failures=1, max_attempts=3)
    night.add("convert", needs=["download"])
    night.add("report", needs=["convert"])
    assert night.runner.run() == "download: done (2 attempts)\nconvert: done\nreport: done"
    assert night.ran == ["download", "download", "convert", "report"]


def test_success_at_the_last_attempt(night):
    night.add("download", failures=2, max_attempts=3)
    night.add("convert", needs=["download"])
    assert night.runner.run() == "download: done (3 attempts)\nconvert: done"


def test_other_jobs_do_not_wait_for_the_retry(night):
    night.add("download", failures=1, max_attempts=2)
    night.add("cleanup")
    night.add("convert", needs=["download", "cleanup"])
    night.runner.run()
    assert night.ran == ["download", "cleanup", "download", "convert"]


def test_a_retry_in_the_middle_of_the_chain(night):
    night.add("download")
    night.add("convert", failures=1, needs=["download"], max_attempts=2)
    night.add("report", needs=["convert"])
    assert night.runner.run() == "download: done\nconvert: done (2 attempts)\nreport: done"


def test_jobs_are_skipped_when_all_attempts_fail(night):
    night.add("download", failures=9, max_attempts=3)
    night.add("convert", needs=["download"])
    night.add("report", needs=["convert"])
    summary = night.runner.run()
    assert summary == "download: failed (3 attempts)\nconvert: skipped\nreport: skipped"
    assert night.ran == ["download"] * 3


def test_only_the_jobs_behind_the_failure_are_skipped(night):
    night.add("a", failures=1)
    night.add("b")
    night.add("c", needs=["a", "b"])
    night.add("d", needs=["b"])
    assert night.runner.run() == "a: failed\nb: done\nc: skipped\nd: done"
