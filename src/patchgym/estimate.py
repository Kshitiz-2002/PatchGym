"""Expected calls, days and cost of a real run, to be stated before it starts.

The numbers per episode are assumptions until the pilot has measured them.
"""

from math import ceil
from typing import NamedTuple

from patchgym.env import Limits
from patchgym.settings import EnvSettings


class Assumed(NamedTuple):
    calls: float
    input_tokens: int
    output_tokens: int


# Per episode. An agent sends its whole history with every call, so its input is large.
ONE_SHOT = Assumed(calls=1.1, input_tokens=2_500, output_tokens=1_200)
AGENT = Assumed(calls=10, input_tokens=45_000, output_tokens=4_000)


def estimate_text(settings: EnvSettings, limits: Limits, tasks: int, pilot_tasks: int) -> str:
    lines = ["Assumptions per episode, to be replaced by the pilot's numbers:"]
    for name, assumed in (("one_shot", ONE_SHOT), ("each agent", AGENT)):
        lines.append(
            f"  {name}: {assumed.calls:g} calls, {assumed.input_tokens:,} input and "
            f"{assumed.output_tokens:,} output tokens"
        )
    for name, per_system in (("Pilot", pilot_tasks), ("Full run", tasks * 3)):
        calls = per_system * (ONE_SHOT.calls + 2 * AGENT.calls)
        most = per_system * (3 + 2 * 3 * limits.max_steps)
        tokens_in = per_system * (ONE_SHOT.input_tokens + 2 * AGENT.input_tokens)
        tokens_out = per_system * (ONE_SHOT.output_tokens + 2 * AGENT.output_tokens)
        dollars = (
            tokens_in * settings.price_input_per_m + tokens_out * settings.price_output_per_m
        ) / 1_000_000
        price = f"${dollars:.2f} at paid prices" if dollars else "cost unknown (no prices in .env)"
        lines.append(
            f"{name}: {per_system * 3} episodes, about {calls:.0f} calls (never more than "
            f"{most} plus retries after 429/503), {ceil(calls / settings.daily_call_cap)} day(s) "
            f"at {settings.daily_call_cap} calls a day, {price}, "
            "$0 within the free quota"
        )
    return "\n".join(lines)
