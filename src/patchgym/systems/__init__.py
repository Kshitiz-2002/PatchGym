"""The three systems under comparison."""

from patchgym.actions import ALL_ACTIONS
from patchgym.env import StepResult
from patchgym.systems.agent import run_agent
from patchgym.systems.one_shot import run_one_shot
from patchgym.systems.session import Session

WITHOUT_TESTS = tuple(name for name in ALL_ACTIONS if name != "run_tests")

# System name -> the actions its environment allows.
SYSTEMS: dict[str, tuple[str, ...]] = {
    "one_shot": WITHOUT_TESTS,
    "agent": ALL_ACTIONS,
    "agent_no_tests": WITHOUT_TESTS,
}


def run_system(name: str, session: Session, task_id: str) -> StepResult:
    if name == "one_shot":
        return run_one_shot(session, task_id)
    return run_agent(session, task_id)
