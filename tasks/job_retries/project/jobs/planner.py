"""Decides what happens next, by looking at the state of all jobs."""

from jobs.job import Job, Status

Jobs = dict[str, Job]


def runnable(job: Job, jobs: Jobs, now: float) -> bool:
    """New jobs, and failed ones that may try again, once everything they need is done."""
    if job.status is Status.FAILED:
        if job.attempts >= job.max_attempts or now < job.retry_at:
            return False
    elif job.status is not Status.WAITING:
        return False
    return all(jobs[name].status is Status.DONE for name in job.needs)


def next_job(jobs: Jobs, now: float) -> Job | None:
    for job in jobs.values():
        if runnable(job, jobs, now):
            return job
    return None


def next_retry(jobs: Jobs) -> float | None:
    """When the next failed job may try again, or None if there is no such job."""
    times = [
        job.retry_at
        for job in jobs.values()
        if job.status is Status.FAILED and job.attempts < job.max_attempts
    ]
    return min(times) if times else None


def skip_blocked(jobs: Jobs) -> None:
    """Skip the jobs that can never run, because something they need did not work."""
    changed = True
    while changed:
        changed = False
        for job in jobs.values():
            blocked = any(
                jobs[name].status in (Status.FAILED, Status.SKIPPED) for name in job.needs
            )
            if job.status is Status.WAITING and blocked:
                job.status = Status.SKIPPED
                changed = True
