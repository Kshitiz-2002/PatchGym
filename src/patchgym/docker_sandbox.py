"""Runs pytest in a locked-down Docker container.

Every container is labelled patchgym=1, and only containers with that label are ever
removed. Files go in as a tar archive on stdin; only text comes out.
"""

import io
import json
import re
import secrets
import subprocess
import tarfile
import time
from pathlib import PurePosixPath
from typing import Self

from patchgym.sandbox import CaseResult, PytestReport
from patchgym.tasks import REPO_ROOT, is_test_file
from patchgym.workspace import Files

IMAGE = "patchgym-sandbox"
LABEL = "patchgym=1"
MAX_CONTAINERS = 2
CONTAINER_LIFETIME = 1800  # seconds; a container left behind by a crash removes itself
TEST_SECONDS = 30

RUN_FLAGS = [
    "--network=none",
    "--user=10001:10001",
    "--read-only",
    "--tmpfs=/work:size=64m,mode=1777",
    "--tmpfs=/tmp:size=64m,mode=1777",
    "--cpus=1",
    "--memory=512m",
    "--memory-swap=512m",
    "--pids-limit=128",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
]


class SandboxError(Exception):
    """Docker itself failed. This is never counted as the agent's failure."""


def docker(*args: str, stdin: bytes = b"", timeout: float = 120) -> str:
    result = subprocess.run(["docker", *args], input=stdin, capture_output=True, timeout=timeout)
    if result.returncode != 0:
        raise SandboxError(f"docker {args[0]} failed: {result.stderr.decode(errors='replace')}")
    return result.stdout.decode(errors="replace").strip()


def build_image() -> None:
    docker("build", "--quiet", "--tag", IMAGE, str(REPO_ROOT / "docker"), timeout=900)


def image_id() -> str:
    return docker("image", "inspect", "--format", "{{.Id}}", IMAGE)


def our_containers(*extra_flags: str) -> list[str]:
    listed = docker("ps", "--quiet", "--no-trunc", f"--filter=label={LABEL}", *extra_flags)
    return listed.split()


def remove_container(container: str) -> None:
    """Remove one container, after checking it carries our label."""
    if container in our_containers("--all"):
        docker("rm", "--force", container)


def make_tar(files: Files) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        folders = {str(parent) for path in files for parent in PurePosixPath(path).parents}
        for folder in sorted(folders - {"."}):
            entry = tarfile.TarInfo(folder)
            entry.type, entry.mode = tarfile.DIRTYPE, 0o755
            archive.addfile(entry)
        for path, text in files.items():
            data = text.encode("utf-8")
            entry = tarfile.TarInfo(path)
            entry.size, entry.mode = len(data), 0o644
            archive.addfile(entry, io.BytesIO(data))
    return buffer.getvalue()


class DockerSandbox:
    """One container. Create it, use it for one episode or one scoring run, close it."""

    def __init__(self, test_seconds: int = TEST_SECONDS) -> None:
        self.test_seconds = test_seconds
        self.container = ""
        self._start()

    def _start(self) -> None:
        deadline = time.monotonic() + 120
        while len(our_containers()) >= MAX_CONTAINERS:
            if time.monotonic() > deadline:
                raise SandboxError(f"{MAX_CONTAINERS} PatchGym containers are already running")
            time.sleep(1)
        self.container = docker(
            "run", "--detach", "--rm", "--init", f"--label={LABEL}", *RUN_FLAGS,
            IMAGE, "sleep", str(CONTAINER_LIFETIME),
        )  # fmt: skip

    def shell(self, command: str, stdin: bytes = b"", timeout: float = 60) -> str:
        """Run a fixed shell command inside the container."""
        return docker("exec", "-i", self.container, "sh", "-c", command, stdin=stdin,
                      timeout=timeout)  # fmt: skip

    def load(self, files: Files) -> None:
        """Replace the project folder with exactly these files."""
        self.shell(
            "rm -rf /work/project && mkdir /work/project && "
            "tar -x --no-same-owner -C /work/project",
            stdin=make_tar(files),
        )

    def add(self, files: Files) -> None:
        self.shell("tar -x --no-same-owner -C /work/project", stdin=make_tar(files))

    def apply_diff(self, diff: str) -> None:
        self.shell(
            "patch -p1 --fuzz=0 --batch --no-backup-if-mismatch -d /work/project",
            stdin=diff.encode("utf-8"),
        )

    def restore_test_files(self, original: Files) -> None:
        """Undo everything a diff did to tests or pytest configuration, and drop symlinks."""
        self.shell(
            "cd /work/project && find . -type l -delete && rm -rf tests hidden_tests && "
            "find . '(' -name conftest.py -o -name pytest.ini -o -name pyproject.toml "
            "-o -name setup.cfg -o -name tox.ini ')' -delete"
        )
        self.add({path: text for path, text in original.items() if is_test_file(path)})

    def run_tests(self, files: Files) -> PytestReport:
        """Run the visible tests against exactly these files."""
        self.load(files)
        return self.pytest("tests")

    def pytest(self, *targets: str) -> PytestReport:
        nonce = secrets.token_hex(16)
        command = ["docker", "exec", "-i", self.container, "sh", "/opt/patchgym/run_tests.sh"]
        started = time.monotonic()
        try:
            result = subprocess.run(
                [*command, str(self.test_seconds), *targets],
                input=f"{nonce}\n".encode(),
                capture_output=True,
                timeout=self.test_seconds + 15,
            )
        except subprocess.TimeoutExpired:
            # A leftover process kept the output open. Start again with a clean container.
            self.close()
            self._start()
            return PytestReport(output="The test run did not end.", cases=None, timed_out=True)
        output = result.stdout.decode(errors="replace")
        errors = result.stderr.decode(errors="replace")
        cases = read_report(errors, nonce)
        if cases is None and "Error response from daemon" in errors:
            raise SandboxError(errors.strip())
        slow = time.monotonic() - started >= self.test_seconds
        return PytestReport(output=output, cases=cases, timed_out=cases is None and slow)

    def close(self) -> None:
        if self.container:
            remove_container(self.container)
            self.container = ""

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def read_report(channel: str, nonce: str) -> list[CaseResult] | None:
    """The report line carrying our nonce, or None if pytest never got to write it."""
    match = re.search(rf"^PATCHGYM {nonce} (.*)$", channel, flags=re.MULTILINE)
    if match is None:
        return None
    return [CaseResult.model_validate(row) for row in json.loads(match[1])]
