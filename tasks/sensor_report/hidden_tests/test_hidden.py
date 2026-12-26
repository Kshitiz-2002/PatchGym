from station.reader import parse_log
from station.report import daily_report
from station.stats import summarize


def test_zero_counts_as_a_reading():
    log = "01:00,-2\n02:00,0\n03:00,5\n"
    assert daily_report("Mon", log) == "Mon: average 1.0, from -2.0 to 5.0 (3 readings)"


def test_a_night_at_exactly_zero():
    log = "01:00,0\n02:00,0.0\n"
    assert daily_report("Mon", log) == "Mon: average 0.0, from 0.0 to 0.0 (2 readings)"


def test_zero_can_be_the_highest_value():
    summary = summarize(parse_log("01:00,-4\n02:00,0\n"))
    assert (summary.lowest, summary.highest, summary.count) == (-4, 0, 2)


def test_failed_readings_are_still_ignored():
    assert daily_report("Mon", "01:00,\n02:00, \n") == "Mon: no data"
    summary = summarize(parse_log("01:00,\n02:00,4\n"))
    assert (summary.count, summary.average) == (1, 4)
