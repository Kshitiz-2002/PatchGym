from datetime import datetime

import pytest

from garage.fees import parking_fee
from garage.ticket import Ticket


def test_short_stops_are_free():
    assert parking_fee("car", 10) == 0


def test_every_started_hour_counts():
    assert parking_fee("car", 11) == 300
    assert parking_fee("car", 90) == 600


def test_daily_maximum():
    assert parking_fee("car", 20 * 60 + 5) == 2400


def test_unknown_kind():
    with pytest.raises(ValueError):
        parking_fee("boat", 90)


def test_receipt():
    ticket = Ticket("AB-123", "van", datetime(2024, 5, 1, 9, 0), datetime(2024, 5, 1, 10, 30))
    assert ticket.receipt() == "AB-123  1h30  9.00"
