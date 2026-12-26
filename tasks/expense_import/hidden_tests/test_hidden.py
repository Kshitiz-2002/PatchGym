import pytest

from expenses.amounts import parse_amount
from expenses.importer import read_csv
from expenses.totals import report, totals


@pytest.mark.parametrize(
    "text, cents",
    [("(80.00)", -8000), ("(1,250.00)", -125000), ("($3.05)", -305), ("(7)", -700)],
)
def test_amounts_in_parentheses_are_negative(text, cents):
    assert parse_amount(text) == cents


def test_a_full_refund_gives_zero():
    text = "date,category,amount\n1 May,Clothing,80.00\n9 May,Clothing,(80.00)\n"
    assert totals(read_csv(text)) == {"clothing": 0}


def test_report_with_a_refund_larger_than_the_costs():
    text = 'date,category,amount\n1 May,Travel,50.00\n2 May,Travel,"(1,250.00)"\n3 May,Food,5.00\n'
    assert report(read_csv(text)) == "food: 5.00\ntravel: -1,200.00"


def test_normal_amounts_are_unchanged():
    assert parse_amount("80.00") == 8000
    assert parse_amount("$1,250.00") == 125000
