from datetime import date

import pytest

from bank.ledger import Ledger
from bank.statement import statement_page


def read_all(ledger, size):
    numbers, cursor = [], None
    for _ in range(50):
        page = statement_page(ledger, size, cursor)
        numbers += [payment.number for payment in page.payments]
        cursor = page.next_cursor
        if cursor is None:
            return numbers
    raise AssertionError("the statement never ends")


@pytest.fixture
def ledger():
    ledger = Ledger()
    for day in (1, 2, 3, 3, 3, 3, 3, 4):
        ledger.book(date(2024, 5, day), -100, "shop")
    return ledger


@pytest.mark.parametrize("size", [1, 2, 3, 5, 100])
def test_every_payment_is_on_exactly_one_page(ledger, size):
    assert read_all(ledger, size) == [8, 7, 6, 5, 4, 3, 2, 1]


def test_payments_booked_for_an_earlier_day(ledger):
    for _ in range(3):
        ledger.book(date(2024, 5, 2), -100, "late")
    assert read_all(ledger, 2) == [8, 7, 6, 5, 4, 3, 11, 10, 9, 2, 1]


def test_a_new_payment_does_not_shift_the_next_page(ledger):
    first = statement_page(ledger, 3)
    ledger.book(date(2024, 5, 9), -100, "new")
    second = statement_page(ledger, 3, first.next_cursor)
    assert [payment.number for payment in second.payments] == [5, 4, 3]


def test_more_than_nine_payments_on_one_day():
    ledger = Ledger()
    for _ in range(12):
        ledger.book(date(2024, 5, 1), -100, "shop")
    assert read_all(ledger, 5) == list(range(12, 0, -1))


def test_one_payment_per_day():
    ledger = Ledger()
    for day in (1, 2, 3):
        ledger.book(date(2024, 5, day), -100, "shop")
    assert read_all(ledger, 1) == [3, 2, 1]


def test_an_empty_statement():
    page = statement_page(Ledger(), 5)
    assert (page.payments, page.next_cursor) == ([], None)
