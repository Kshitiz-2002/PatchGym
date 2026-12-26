from datetime import date

import pytest

from bank.ledger import Ledger
from bank.statement import statement_page


@pytest.fixture
def ledger():
    ledger = Ledger()
    for day in range(1, 6):
        ledger.book(date(2024, 5, day), 100 * day, f"payment {day}")
    return ledger


def test_balance(ledger):
    assert ledger.balance() == 1500


def test_pages(ledger):
    first = statement_page(ledger, 2)
    assert [payment.number for payment in first.payments] == [5, 4]
    second = statement_page(ledger, 2, first.next_cursor)
    assert [payment.number for payment in second.payments] == [3, 2]
    third = statement_page(ledger, 2, second.next_cursor)
    assert [payment.number for payment in third.payments] == [1]
    assert third.next_cursor is None


def test_page_size_is_checked(ledger):
    with pytest.raises(ValueError):
        statement_page(ledger, 0)
