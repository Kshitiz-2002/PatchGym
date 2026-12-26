import pytest

from station.reader import parse_line
from station.report import daily_report


def test_report():
    log = "06:00,10\n12:00,20.5\n18:00,14.5\n"
    assert daily_report("Mon", log) == "Mon: average 15.0, from 10.0 to 20.5 (3 readings)"


def test_failed_readings_are_not_counted():
    log = "06:00,10\n12:00,\n18:00,20\n"
    assert daily_report("Tue", log) == "Tue: average 15.0, from 10.0 to 20.0 (2 readings)"


def test_empty_log():
    assert daily_report("Wed", "") == "Wed: no data"


def test_bad_line():
    with pytest.raises(ValueError):
        parse_line("yesterday,3")
