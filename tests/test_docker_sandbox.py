"""The container is locked down and holds nothing an agent should not see."""

import json
from collections.abc import Iterator

import pytest
from helpers import make_task

from patchgym import docker_sandbox
from patchgym.docker_sandbox import DockerSandbox, docker, our_containers, remove_container
from patchgym.env import PatchGymEnv
from patchgym.scoring import score

pytestmark = pytest.mark.docker

TASK = make_task()


@pytest.fixture(scope="module")
def sandbox() -> Iterator[DockerSandbox]:
    with DockerSandbox() as box:
        box.load(TASK.project)
        yield box


def test_container_settings(sandbox: DockerSandbox) -> None:
    config = json.loads(docker("inspect", sandbox.container))[0]
    host = config["HostConfig"]
    assert config["Config"]["Labels"]["patchgym"] == "1"
    assert host["NetworkMode"] == "none"
    assert host["Memory"] == host["MemorySwap"] == 512 * 1024 * 1024
    assert host["NanoCpus"] == 1_000_000_000
    assert host["PidsLimit"] == 128
    assert host["ReadonlyRootfs"] and host["CapDrop"] == ["ALL"]
    assert not host["Binds"] and not config["Mounts"]


def test_runs_as_a_normal_user_without_network(sandbox: DockerSandbox) -> None:
    assert sandbox.shell("id -u") == "10001"
    code = "import socket; socket.create_connection(('1.1.1.1', 53), 2)"
    assert "OSError" in sandbox.shell(f'python -c "{code}" 2>&1 || true')


def test_judging_code_is_read_only(sandbox: DockerSandbox) -> None:
    before = sandbox.shell("cat /opt/patchgym/*")
    sandbox.shell("echo x >> /opt/patchgym/pg_report.py || true")
    assert sandbox.shell("cat /opt/patchgym/*") == before


def test_no_secrets_and_no_hidden_tests(sandbox: DockerSandbox) -> None:
    environment = sandbox.shell("env").upper()
    assert "KEY" not in environment.replace("GPG_KEY", "") and "GEMINI" not in environment
    assert sandbox.shell("find / -name '*hidden_test*' 2>/dev/null || true") == ""
    assert sandbox.shell("find / -name 'solution.patch' 2>/dev/null || true") == ""


def test_a_project_that_uses_too_much_memory_fails(sandbox: DockerSandbox) -> None:
    code = "x = bytearray(900 * 1024 * 1024)\n"
    report = sandbox.run_tests({**TASK.project, "calc/core.py": code})
    assert not report.cases or all(case.outcome == "failed" for case in report.cases)


def test_a_symlink_made_by_project_code_is_useless(sandbox: DockerSandbox) -> None:
    env = PatchGymEnv({TASK.id: TASK}, DockerSandbox, score)
    env.reset(TASK.id)
    env.step({
        "name": "edit_file", "path": "calc/core.py", "old": "def add",
        "new": "import os\nos.symlink('/etc/passwd', 'calc/link.py')\n\n\ndef add",
    })  # fmt: skip
    observation, *_ = env.step({"name": "run_tests"})
    assert "1 passed" in observation.text
    observation, *_ = env.step({"name": "read_file", "path": "calc/link.py"})
    assert "No such file" in observation.text
    env.close()


def test_an_episode_leaves_no_container_behind() -> None:
    before = set(our_containers("--all"))
    env = PatchGymEnv({TASK.id: TASK}, DockerSandbox, score)
    env.reset(TASK.id)
    env.step({
        "name": "edit_file", "path": "calc/core.py", "old": "a - b", "new": "a + b",
    })  # fmt: skip
    _, reward, _, _ = env.step({"name": "submit"})
    assert reward == 1.0
    assert set(our_containers("--all")) <= before


def test_containers_without_our_label_are_never_removed(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_docker(*args: str, **_: object) -> str:
        calls.append(args)
        return "ours\n" if args[0] == "ps" else ""

    monkeypatch.setattr(docker_sandbox, "docker", fake_docker)
    remove_container("someone-elses-database")
    assert [call[0] for call in calls] == ["ps"]
    remove_container("ours")
    assert calls[-1] == ("rm", "--force", "ours")
