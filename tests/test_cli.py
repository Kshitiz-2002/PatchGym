import sys

import pytest

from patchgym import cli


def test_real_runs_need_the_owners_words(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "build_image", lambda: pytest.fail("must stop before this"))
    monkeypatch.setattr(sys, "argv", ["patchgym", "run", "x", "--provider", "gemini"])
    with pytest.raises(SystemExit, match="start real runs"):
        cli.main()
