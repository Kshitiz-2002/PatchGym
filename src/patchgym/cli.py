"""Command line: python -m patchgym <command>."""

import argparse
import sys

from patchgym.demo import demo_script
from patchgym.docker_sandbox import (
    MAX_CONTAINERS,
    build_image,
    our_containers,
    remove_container,
)
from patchgym.env import Limits
from patchgym.estimate import estimate_text
from patchgym.freeze import FreezeError
from patchgym.pages import review_page, write_page, write_results_pages
from patchgym.providers.base import Provider, RunPaused
from patchgym.providers.fake import FakeProvider
from patchgym.providers.gemini import DailyCallCap, GeminiProvider
from patchgym.report import make_report
from patchgym.runner import RESULTS_DIR, Episode, MakeProvider, Runner, load_run, new_manifest
from patchgym.settings import MAX_OUTPUT_TOKENS, TEMPERATURE, load_settings
from patchgym.tasks import REPO_ROOT, Task, load_tasks

SITE = REPO_ROOT / "site"
PILOT_TASKS = ["parking_garage", "event_bus", "note_sync"]
CONFIRMATION = "start real runs"


def fake_providers(tasks: dict[str, Task], limits: Limits) -> MakeProvider:
    order = list(tasks)

    def make(episode: Episode) -> Provider:
        number = order.index(episode.task) + episode.repeat
        task = tasks[episode.task]
        return FakeProvider(demo_script(task, episode.system, number, limits.max_steps))

    return make


def gemini_providers(limits: Limits) -> MakeProvider:
    settings = load_settings()
    if not settings.gemini_api_key or not settings.gemini_model:
        sys.exit("Set GEMINI_API_KEY and GEMINI_MODEL in .env")
    cap = DailyCallCap(RESULTS_DIR / "calls.json", settings.daily_call_cap)
    provider = GeminiProvider(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        cap=cap,
        temperature=TEMPERATURE,
        max_output_tokens=MAX_OUTPUT_TOKENS,
        seconds_between_calls=settings.min_seconds_between_calls,
    )

    def make(episode: Episode) -> Provider:
        # Do not begin an episode that today's quota cannot finish.
        needed = 1 if episode.system == "one_shot" else limits.max_steps
        if cap.remaining() < needed:
            raise RunPaused(
                f"{cap.remaining()} calls left today of DAILY_CALL_CAP={cap.cap}, "
                f"but the next episode may need {needed}"
            )
        return provider

    return make


def run(args: argparse.Namespace) -> None:
    real = args.provider == "gemini"
    if real and args.confirm != CONFIRMATION:
        sys.exit(f'Real API calls need: --confirm "{CONFIRMATION}"')
    settings = load_settings()
    tasks = load_tasks()
    limits = Limits()
    name = f"{'real' if real else 'fake'}-{args.name}"
    build_image()
    try:
        manifest = new_manifest(
            name=name,
            fake=not real,
            model=settings.gemini_model if real else FakeProvider.model,
            tasks=PILOT_TASKS if args.pilot else list(tasks),
            repeats=1 if args.pilot else 3,
            temperature=TEMPERATURE,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            limits=limits,
            price_input_per_m=settings.price_input_per_m,
            price_output_per_m=settings.price_output_per_m,
        )
        providers = gemini_providers(limits) if real else fake_providers(tasks, limits)
        runner = Runner(RESULTS_DIR / name, manifest, tasks, providers)
        # Real calls go one after the other, because the rate limit is shared.
        complete = runner.run(workers=1 if real else MAX_CONTAINERS)
    except FreezeError as error:
        sys.exit(f"Stopped: {error}")
    print("Run complete" if complete else "Run not complete")


def report(args: argparse.Namespace) -> None:
    folder = RESULTS_DIR / args.name
    if not (folder / "run.json").exists():
        sys.exit(f"No run called {args.name!r} in {RESULTS_DIR}")
    text = make_report(*load_run(folder))
    out = SITE / args.name
    write_results_pages(folder, out)
    (out / "report.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"Pages: {out / 'index.html'}")


def review(_: argparse.Namespace) -> None:
    write_page(SITE / "review.html", "PatchGym task review", review_page(load_tasks()))
    print(f"Page: {SITE / 'review.html'}")


def estimate(_: argparse.Namespace) -> None:
    print(estimate_text(load_settings(), Limits(), len(load_tasks()), len(PILOT_TASKS)))


def clean(_: argparse.Namespace) -> None:
    """Remove containers with the label patchgym=1, and no others."""
    containers = our_containers("--all")
    for container in containers:
        remove_container(container)
    print(f"Removed {len(containers)} PatchGym containers")


def main() -> None:
    parser = argparse.ArgumentParser(prog="patchgym", description="PatchGym benchmark")
    commands = parser.add_subparsers(required=True, metavar="command")

    command = commands.add_parser("run", help="play the missing episodes of a run")
    command.add_argument("name", help="the run's name; the same name continues a run")
    command.add_argument("--provider", choices=["fake", "gemini"], default="fake")
    command.add_argument("--pilot", action="store_true", help="3 tasks, 1 run each")
    command.add_argument("--confirm", default="", help="needed for real API calls")
    command.set_defaults(action=run)

    command = commands.add_parser("report", help="print a run's report and build its pages")
    command.add_argument("name", help="folder name in results/")
    command.set_defaults(action=report)

    for name, action, text in [
        ("review", review, "build the task review page"),
        ("estimate", estimate, "expected calls, days and cost of real runs"),
        ("clean", clean, "remove leftover PatchGym containers"),
    ]:
        commands.add_parser(name, help=text).set_defaults(action=action)

    args = parser.parse_args()
    args.action(args)
