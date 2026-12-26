import pytest

from updater.catalog import read_catalog
from updater.check import find_update
from updater.version import parse_version

RELEASES = read_catalog(["1.8.0", "1.9.0", "1.9.2", "2.0.0 beta"])


def test_finds_the_newest_release():
    assert find_update("1.8.0", RELEASES) == "1.9.2"


def test_up_to_date():
    assert find_update("1.9.2", RELEASES) is None


def test_beta_channel():
    assert find_update("v1.9.2", RELEASES, beta=True) == "2.0.0"


def test_bad_version():
    with pytest.raises(ValueError):
        parse_version("1.9")
