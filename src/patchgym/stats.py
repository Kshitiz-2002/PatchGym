"""Confidence intervals that resample tasks.

Three runs of one task are not three independent observations: an easy task is solved every
time. So the tasks are drawn again with replacement, and each drawn task brings all its runs.
"""

import random
from collections.abc import Mapping
from statistics import mean
from typing import NamedTuple

RESAMPLES = 10_000


class Interval(NamedTuple):
    estimate: float
    low: float
    high: float


def bootstrap(value_per_task: list[float], seed: int = 0) -> Interval:
    """Mean over tasks with a 95% percentile interval."""
    if not value_per_task:
        raise ValueError("no tasks")
    generator = random.Random(seed)
    size = len(value_per_task)
    means = sorted(sum(generator.choices(value_per_task, k=size)) / size for _ in range(RESAMPLES))
    low, high = means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]
    return Interval(mean(value_per_task), low, high)


def task_means(rewards: Mapping[str, list[float]]) -> dict[str, float]:
    """Task -> success rate over its runs."""
    return {task: mean(values) for task, values in rewards.items()}


def paired_difference(
    first: Mapping[str, list[float]], second: Mapping[str, list[float]]
) -> Interval:
    """first minus second, on tasks that both have. Each resample uses the same tasks for both."""
    a, b = task_means(first), task_means(second)
    return bootstrap([a[task] - b[task] for task in sorted(a.keys() & b.keys())])
