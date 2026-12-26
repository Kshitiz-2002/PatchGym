# Decisions

Each entry gives the choice, the alternative, and the reason.

## Environment

**The agent's files are a dictionary on the host, not a folder in the container.**
Alternative: let the agent read and write files inside Docker.
Reason: `../secret` and symlinks have nothing to reach, because a path is only a dictionary key.
The container gets a copy when tests run, and nothing is read back.

**The agent can edit files but not create them.**
Alternative: a `create_file` action.
Reason: the specification lists six actions. Every reference fix can be made with `edit_file`,
and the validator checks this.

**Edits must match exactly once.**
Alternative: line numbers or full diffs.
Reason: models count lines badly, and a wrong diff is hard to explain back to them. "Occurs more
than once" is an error the model can act on.

**Waiting for the API quota does not count towards the time limit.**
Alternative: count wall time.
Reason: a slow free tier would otherwise look like a slow agent.

## Sandbox and scoring

**The Docker command line, called with `subprocess`.**
Alternative: the Docker SDK for Python.
Reason: no extra dependency, and each command can be tried in a terminal.

**The exit code of pytest is ignored.**
Alternative: treat exit code 0 as success.
Reason: `os._exit(0)` in the project gives exit code 0 without running a test. A plugin in the
image reports each test, marked with a random number that the host sent. No report means failure.

**A canary test that must fail.**
Alternative: trust the reported passes.
Reason: project code can patch pytest so that every test passes. Then the canary passes too, and
the result is rejected.

**What this does not stop.** Project code shares a process with pytest. Code that searches memory
for the random number and forges a report with a failing canary would win. Running pytest and the
project in separate processes would prevent it, but the tests could then not call functions
directly.

**Reward depends on hidden tests only.** Visible tests also run at scoring, but only to classify
failures. The hidden tests include checks for behaviour that must not break.

**At most two containers.** The sandbox counts containers with the label `patchgym=1` before it
starts one. An episode closes its own container before scoring starts another.

## Tasks

**Visible tests pass before the fix.**
Alternative: ship a failing test with some tasks.
Reason: this is what a real bug report looks like, and one rule for all tasks is easy to explain.
The price is that `run_tests` helps only against new mistakes, unless the agent adds a test of its
own. The prompt tells it that it can. This choice probably makes the measured value of `run_tests`
smaller.

**The validator rejects failures by import, name or attribute errors.**
Alternative: accept any failing test.
Reason: such a failure means that the hidden test asks for something the issue never mentioned.

**`PYTHONHASHSEED=0` in the image.**
Alternative: random hashing.
Reason: a task must not pass or fail depending on set order. The validator's three runs catch
other kinds of flakiness.

## Systems

**Actions are JSON in the reply text.**
Alternative: the provider's function calling.
Reason: all three systems use the same channel, raw replies stay readable, and another provider can
be added easily.

**One retry rule.** A reply that is not JSON in the right format is sent back with the error, at
most twice per model turn, for every system. After that the episode ends as `format_error`, and the
work so far is scored.

**Differences between the systems that have to exist:**

- The one-shot system gets all files in the prompt. The agent gets the file list and reads what it
  wants.
- The one-shot system sees files without line numbers. `read_file` adds them.
- An edit that cannot be applied is skipped in the one-shot system. The agent sees the error and can
  try again. This feedback is part of what a loop is.
- The retry rule applies per model turn, so an agent with ten turns has more chances to hit it, and
  more retries in total.
- The version without tests lacks the line about `run_tests` in its prompt. Nothing else differs,
  and a unit test checks this.

**Temperature 1.0.**
Alternative: 0.
Reason: three runs per task are only useful if they can differ.

## Evaluation

**Bootstrap over tasks, paired by task.**
Alternative: resample the 180 episodes.
Reason: runs of one task are alike. Resampling episodes would pretend there are three times as many
observations and give intervals that are too narrow.

**Failure classes come from fixed rules.**
Alternative: let a model read the transcripts.
Reason: rules give the same answer every time. They are coarse: "wrong diagnosis" means that no file
from the reference fix was edited, although another file could also be a valid place for a fix. The
rules are checked in this order: format error, limit reached, wrong diagnosis, broke other tests,
wrong fix. "Ran out of steps" includes the token and time limits, and the stop reason tells which.

**API trouble is not a failure of the agent.** If the call cap is reached or Gemini stays
unavailable, the attempt is kept without a result and the episode is played again later. Such a
replay can use up calls, so an episode only starts if the cap has room for all its steps.

**The freeze covers all of `src/`.**
Alternative: only prompts and systems.
Reason: one simple rule. The cost is that even a change to a report page stops an open run. Finish
the run first.

**The fake provider gives all systems the same behaviour.**
Alternative: random success rates.
Reason: a fake report should not look like a finding. All pages and reports of fake runs say so.
