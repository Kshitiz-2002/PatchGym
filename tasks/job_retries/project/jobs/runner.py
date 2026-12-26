"""Runs all jobs in the right order."""

from collections.abc import Callable

from jobs.backoff import delay_after
from jobs.job import Job, Status
from jobs.planner import Jobs, next_job, next_retry, skip_blocked


class Runner:
    def __init__(self, clock: Callable[[], float], sleep: Callable[[float], None]) -> None:
        self._clock = clock
        self._sleep = sleep
        self._jobs: Jobs = {}

    def add(self, job: Job) -> None:
        """Jobs must be added after the jobs that they need."""
        for name in job.needs:
            if name not in self._jobs:
                raise ValueError(f"{job.name} needs the unknown job {name}")
        self._jobs[job.name] = job

    def run(self) -> str:
        while True:
            skip_blocked(self._jobs)
            job = next_job(self._jobs, self._clock())
            if job is not None:
                self._attempt(job)
                continue
            retry_at = next_retry(self._jobs)
            if retry_at is None:
                return self.summary()
            self._sleep(max(0.0, retry_at - self._clock()))

    def _attempt(self, job: Job) -> None:
        job.attempts += 1
        try:
            job.action()
        except Exception:
            job.status = Status.FAILED
            job.retry_at = self._clock() + delay_after(job.attempts)
        else:
            job.status = Status.DONE

    def summary(self) -> str:
        lines = []
        for job in self._jobs.values():
            note = f" ({job.attempts} attempts)" if job.attempts > 1 else ""
            lines.append(f"{job.name}: {job.status.value}{note}")
        return "\n".join(lines)
