# PatchGym

PatchGym measures how well AI agents fix bugs in small Python projects. Hidden tests decide
whether a bug is fixed, so no AI judge is involved.

**The question:** does an agent loop beat a single model call, and how much of the gain comes
from being able to run tests?

## Results

None yet. No real model has been run. This section stays empty until then.

Runs whose name begins with `fake-` are played by scripts to test the pipeline. Their numbers
mean nothing.

## How it works

Three systems try to fix the same 20 bugs, three times each (180 episodes):

| System | What it does |
| --- | --- |
| `one_shot` | Sees the issue and all code, returns its edits in one reply |
| `agent` | Works in a loop: list, read, search, edit, run tests, submit |
| `agent_no_tests` | The same loop without the `run_tests` action |

An episode goes like this:

1. `env.reset(task_id)` starts a fresh Docker container and returns the user's bug report.
2. The system calls `env.step(action)` until it submits or reaches a limit (20 steps, 200,000
   tokens or 10 minutes).
3. The agent's container is removed. The diff is applied to a clean copy in a new container, the
   original tests are restored, the hidden tests are added, and everything is run.
4. The reward is 1 if all hidden tests pass, otherwise 0.

The model is called from the host. Containers have no network, no key, and no hidden tests or
reference fixes. `docs/DECISIONS.md` explains the choices.

The 20 tasks (7 easy, 7 medium, 6 hard) were written for this project. Each has a bug report
that does not name the cause. The visible tests pass even with the bug, as they would in a real
project, so an agent has to write its own test if it wants to see the failure.

## Run it

You need Python 3.11 and Docker.

```
python -m venv .venv
.venv/Scripts/activate            # Linux and macOS: source .venv/bin/activate
pip install -e ".[dev]"

sh check.sh                       # lint, types and unit tests
validate_tasks                    # every task, three runs before and after its fix
pytest -m docker                  # sandbox and cheating tests

patchgym review                   # builds site/review.html to check the tasks
patchgym run demo                 # full run with the fake provider, called fake-demo
patchgym report fake-demo         # report, plus pages to replay each episode
patchgym estimate                 # expected calls, days and cost of real runs
patchgym clean                    # removes leftover containers labelled patchgym=1
```

A run can be stopped at any time. The same command continues it and only plays what is missing.

### Real runs

Copy `.env.example` to `.env` and fill it in. Code, prompts and tasks must be committed first. A
run records the commit and stops if any of them change.

```
patchgym run pilot --pilot --provider gemini --confirm "start real runs"
patchgym run main --provider gemini --confirm "start real runs"
```

`DAILY_CALL_CAP` counts every request, including retries. When it is reached the run pauses.

## Limits

- 20 tasks can only show large differences between systems. The intervals in the report resample
  tasks, because three runs of one task are not independent.
- The projects are small (3 to 8 files). Results may not carry over to large code bases.
- One person's idea of a realistic bug, written with AI help, and not yet reviewed by a human.
  Every task is marked `needs human check` until that happens.
- Only one model and one prompt per system are compared.
- Code under test runs in the same process as pytest. The scorer catches early exits, patched
  pytest and forged reports, but code written to attack this exact scorer could get through.
- The value measured for `run_tests` depends on the setup: visible tests pass before the fix.
