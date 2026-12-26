from datetime import date

import pytest

from library.desk import Desk, LoanError


@pytest.fixture
def desk():
    return Desk()


def test_borrow(desk):
    assert desk.borrow("Kim", "Dune", "book", date(2024, 3, 1)).due == date(2024, 3, 22)
    with pytest.raises(LoanError):
        desk.borrow("Lee", "Dune", "book", date(2024, 3, 2))


def test_not_due_on_a_sunday(desk):
    assert desk.borrow("Kim", "Alien", "film", date(2024, 3, 3)).due == date(2024, 3, 11)


def test_renew_on_the_last_day(desk):
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    assert desk.renew("Dune", date(2024, 3, 22)) == date(2024, 4, 12)


def test_an_overdue_book_cannot_be_renewed(desk):
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    with pytest.raises(LoanError):
        desk.renew("Dune", date(2024, 3, 23))


def test_fines(desk):
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    assert desk.give_back("Dune", date(2024, 3, 25)) == 75
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    assert desk.give_back("Dune", date(2024, 12, 1)) == 1000
