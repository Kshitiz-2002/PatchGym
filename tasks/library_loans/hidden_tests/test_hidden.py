from datetime import date

import pytest

from library.desk import Desk, LoanError


@pytest.fixture
def desk():
    return Desk()


def test_an_early_renewal_adds_a_full_period(desk):
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    assert desk.renew("Dune", date(2024, 3, 5)) == date(2024, 4, 12)


def test_two_renewals_on_the_same_day(desk):
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    desk.renew("Dune", date(2024, 3, 1))
    assert desk.renew("Dune", date(2024, 3, 1)) == date(2024, 5, 3)


def test_a_renewal_is_not_due_on_a_sunday(desk):
    # Borrowed on a Sunday: the first due date moves from Sunday to Monday, 11 March.
    desk.borrow("Kim", "Alien", "film", date(2024, 3, 3))
    assert desk.renew("Alien", date(2024, 3, 4)) == date(2024, 3, 18)


def test_no_fine_after_an_early_renewal(desk):
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    desk.renew("Dune", date(2024, 3, 5))
    assert desk.give_back("Dune", date(2024, 4, 12)) == 0


def test_only_two_renewals(desk):
    desk.borrow("Kim", "News", "magazine", date(2024, 3, 1))
    desk.renew("News", date(2024, 3, 1))
    desk.renew("News", date(2024, 3, 1))
    with pytest.raises(LoanError):
        desk.renew("News", date(2024, 3, 1))


def test_overdue_books_cannot_be_renewed(desk):
    desk.borrow("Kim", "Dune", "book", date(2024, 3, 1))
    with pytest.raises(LoanError):
        desk.renew("Dune", date(2024, 3, 23))
