import pytest

from billing.invoice import Invoice, Line
from billing.money import divide
from billing.refund import Refunds
from billing.report import revenue_table


def test_rounding():
    assert [divide(n, 10) for n in (4, 5, 14, 15)] == [0, 1, 1, 2]


def test_without_discount():
    invoice = Invoice([Line("Dune", "books", 1250), Line("Tea", "food", 399)])
    assert invoice.total() == 1649
    assert revenue_table(invoice) == "books: 12.50\nfood: 3.99\ntotal: 16.49"
    assert Refunds(invoice).give_back(1) == 399


def test_with_discount():
    invoice = Invoice([Line("Dune", "books", 1000), Line("Tea", "food", 500)], 20)
    assert invoice.total() == 1200
    assert revenue_table(invoice) == "books: 8.00\nfood: 4.00\ntotal: 12.00"
    assert Refunds(invoice).give_back(0) == 800


def test_an_item_can_be_returned_once():
    refunds = Refunds(Invoice([Line("Tea", "food", 399)]))
    refunds.give_back(0)
    with pytest.raises(ValueError):
        refunds.give_back(0)


def test_discount_is_checked():
    with pytest.raises(ValueError):
        Invoice([], 120)
