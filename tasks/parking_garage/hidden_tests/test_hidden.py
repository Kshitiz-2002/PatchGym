from datetime import datetime

import pytest

from garage.fees import parking_fee
from garage.ticket import Ticket


@pytest.mark.parametrize(
    "minutes, fee", [(59, 300), (60, 300), (61, 600), (120, 600), (121, 900), (180, 900)]
)
def test_hour_boundaries(minutes, fee):
    assert parking_fee("car", minutes) == fee


def test_exactly_one_day_costs_the_daily_maximum():
    assert parking_fee("van", 24 * 60) == 3600
    assert parking_fee("van", 2 * 24 * 60) == 7200


def test_the_next_day_starts_a_new_hour():
    assert parking_fee("van", 24 * 60 + 1) == 3600 + 450


def test_receipt_for_one_hour():
    ticket = Ticket("X", "car", datetime(2024, 5, 1, 9, 0), datetime(2024, 5, 1, 10, 0))
    assert ticket.receipt() == "X  1h00  3.00"


def test_free_minutes_are_unchanged():
    assert parking_fee("car", 0) == 0
    assert parking_fee("car", 10) == 0
    assert parking_fee("car", 11) == 300
