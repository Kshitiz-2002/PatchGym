import pytest

from billing.invoice import Invoice, Line
from billing.refund import Refunds
from billing.report import revenue_by_group, revenue_table

ORDERS = [
    ([335, 335, 335], 10),
    ([1, 1, 1, 1, 1], 50),
    ([999, 1, 250, 333], 15),
    ([105, 105], 10),
    ([0, 0, 777], 33),
    ([1234, 0, 5], 100),
]


def make(prices, percent, groups=("books", "food")):
    lines = [
        Line(f"item {n}", groups[n % len(groups)], cents) for n, cents in enumerate(prices)
    ]
    return Invoice(lines, percent)


def test_the_table_for_three_books():
    invoice = make([335, 335, 335], 10, groups=("books",))
    assert revenue_table(invoice) == "books: 9.04\ntotal: 9.04"


@pytest.mark.parametrize("prices, percent", ORDERS)
def test_groups_add_up_to_the_total(prices, percent):
    invoice = make(prices, percent)
    assert sum(revenue_by_group(invoice).values()) == invoice.total()


@pytest.mark.parametrize("prices, percent", ORDERS)
def test_all_refunds_add_up_to_the_total(prices, percent):
    invoice = make(prices, percent)
    refunds = Refunds(invoice)
    assert sum(refunds.give_back(n) for n in range(len(prices))) == invoice.total()


@pytest.mark.parametrize("prices, percent", ORDERS)
def test_every_refund_is_close_to_the_exact_share(prices, percent):
    refunds = Refunds(make(prices, percent))
    for index, cents in enumerate(prices):
        amount = refunds.give_back(index)
        assert 0 <= amount <= cents
        assert abs(amount - cents * (100 - percent) / 100) <= 1.5


def test_refunds_do_not_depend_on_their_order():
    invoice = make([999, 1, 250, 333], 15)
    forwards, backwards = Refunds(invoice), Refunds(invoice)
    first = [forwards.give_back(n) for n in range(4)]
    second = [backwards.give_back(n) for n in reversed(range(4))]
    assert first == second[::-1]


def test_totals_are_unchanged():
    assert make([335, 335, 335], 10).total() == 904
    assert make([1000, 500], 20).total() == 1200
