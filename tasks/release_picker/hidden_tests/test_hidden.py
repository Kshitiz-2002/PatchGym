import pytest

from updater.catalog import read_catalog
from updater.check import find_update
from updater.version import parse_version

RELEASES = read_catalog(["1.8.0", "1.9.2", "1.10.0", "1.2.11"])


def test_two_digit_minor_version_is_newer():
    assert find_update("1.9.2", RELEASES) == "1.10.0"
    assert find_update("1.8.0", RELEASES) == "1.10.0"


def test_nothing_newer_than_the_two_digit_version():
    assert find_update("1.10.0", RELEASES) is None


@pytest.mark.parametrize(
    "older, newer", [("9.0.0", "10.0.0"), ("1.9.0", "1.10.0"), ("1.0.9", "1.0.10")]
)
def test_every_part_is_compared_as_a_number(older, newer):
    assert find_update(older, read_catalog([newer])) == newer
    assert find_update(newer, read_catalog([older])) is None


def test_versions_are_printed_as_before():
    assert str(parse_version("v1.10.3")) == "1.10.3"


def test_simple_updates_still_work():
    assert find_update("1.8.0", read_catalog(["1.9.0", "1.8.0"])) == "1.9.0"
