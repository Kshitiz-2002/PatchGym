"""Turns the results of a run into a Markdown report."""

from collections import Counter
from statistics import mean

from patchgym.failures import FAILURE_CLASSES
from patchgym.runner import EpisodeResult, Manifest
from patchgym.stats import Interval, bootstrap, paired_difference, task_means
from patchgym.tasks import DIFFICULTIES

FAKE_WARNING = (
    "FAKE DATA: these episodes were played by scripts, not by a model. "
    "The numbers only show that the pipeline works."
)
COMPARISONS = [
    ("agent", "one_shot", "Does the agent loop beat a single call?"),
    ("agent", "agent_no_tests", "How much comes from running tests?"),
    ("agent_no_tests", "one_shot", "How much comes from the loop without tests?"),
]


def rewards_by_task(results: list[EpisodeResult], system: str) -> dict[str, list[float]]:
    rewards: dict[str, list[float]] = {}
    for result in results:
        if result.system == system:
            rewards.setdefault(result.task, []).append(result.reward)
    return rewards


def cost(result: EpisodeResult, manifest: Manifest) -> float:
    """USD at paid prices, also if the calls were free."""
    return (
        result.input_tokens * manifest.price_input_per_m
        + result.output_tokens * manifest.price_output_per_m
    ) / 1_000_000


def percent(interval: Interval) -> str:
    return f"{interval.estimate:.0%} [{interval.low:.0%}, {interval.high:.0%}]"


def points(interval: Interval) -> str:
    low, high = interval.low * 100, interval.high * 100
    return f"{interval.estimate * 100:+.0f} points [{low:+.0f}, {high:+.0f}]"


def verdict(interval: Interval) -> str:
    if interval.low > 0:
        return "the first system is better"
    if interval.high < 0:
        return "the second system is better"
    return "no difference shown"


def markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [headers, ["---"] * len(headers), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def summary_rows(manifest: Manifest, results: list[EpisodeResult]) -> list[list[str]]:
    """One row per system and difficulty, averages per episode."""
    rows = []
    for system in manifest.systems:
        for level in ("all", *DIFFICULTIES):
            chosen = [
                result
                for result in results
                if result.system == system and level in ("all", result.difficulty)
            ]
            if not chosen:
                continue
            success = bootstrap(list(task_means(rewards_by_task(chosen, system)).values()))
            rows.append([
                system, level, str(len(chosen)), percent(success),
                f"{mean(result.steps for result in chosen):.1f}",
                f"{mean(result.calls for result in chosen):.1f}",
                f"{mean(result.input_tokens for result in chosen):,.0f}",
                f"{mean(result.output_tokens for result in chosen):,.0f}",
                f"{mean(cost(result, manifest) for result in chosen):.4f}",
                f"{mean(result.latency_seconds for result in chosen):.1f}",
            ])  # fmt: skip
    return rows


SUMMARY_HEADERS = [
    "System", "Tasks", "Episodes", "Success [95% CI]", "Steps", "Calls", "Input tokens",
    "Output tokens", "Cost (USD)", "Model time (s)",
]  # fmt: skip


COMPARISON_HEADERS = ["Question", "Difference", "Success rate [95% CI]", "Reading"]


def comparison_rows(results: list[EpisodeResult]) -> list[list[str]]:
    rows = []
    for first, second, question in COMPARISONS:
        a, b = rewards_by_task(results, first), rewards_by_task(results, second)
        if a.keys() & b.keys():
            interval = paired_difference(a, b)
            rows.append([question, f"{first} - {second}", points(interval), verdict(interval)])
    return rows


def failure_rows(manifest: Manifest, results: list[EpisodeResult]) -> list[list[str]]:
    rows = []
    for system in manifest.systems:
        counts = Counter(result.failure for result in results if result.system == system)
        rows.append([system, *(str(counts[name]) for name in FAILURE_CLASSES)])
    return rows


def reading_note(manifest: Manifest) -> str:
    return (
        f"The intervals resample the {len(manifest.tasks)} tasks, not the episodes, because "
        "runs of one task are not independent. With at most 20 tasks this benchmark can only "
        'show large differences. "No difference shown" does not mean that the systems are '
        "equally good."
    )


def make_report(manifest: Manifest, results: list[EpisodeResult]) -> str:
    expected = len(manifest.episodes())
    parts = [f"# Results of run {manifest.name}"]
    if manifest.fake:
        parts.append(f"> **{FAKE_WARNING}**")
    parts.append(
        f"Model {manifest.model}, temperature {manifest.temperature}, commit "
        f"{manifest.commit[:10]}. {len(results)} of {expected} episodes."
    )
    if len(results) < expected:
        parts.append("**This run is not complete. The numbers can still change.**")
    if results:
        parts += [
            "## Success and effort",
            "Averages per episode. The cost uses paid prices, even if the calls were free.",
            markdown_table(SUMMARY_HEADERS, summary_rows(manifest, results)),
            "## Comparisons",
            markdown_table(COMPARISON_HEADERS, comparison_rows(results)),
            "## Failures",
            markdown_table(["System", *FAILURE_CLASSES], failure_rows(manifest, results)),
        ]
    parts += ["## How to read this", reading_note(manifest)]
    return "\n\n".join(parts) + "\n"
