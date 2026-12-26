import pytest

from expenses.amounts import format_amount, parse_amount
from expenses.importer import read_csv
from expenses.totals import report


def test_parse_amount():
    assert parse_amount("12.50") == 1250
    assert parse_amount("$1,200.00") == 120000
    assert parse_amount(" 7 ") == 700


def test_bad_amounts():
    for text in ("", "abc", "1,20.00", "5.1"):
        with pytest.raises(ValueError):
            parse_amount(text)


def test_format_amount():
    assert format_amount(123456) == "1,234.56"
    assert format_amount(-50) == "-0.50"


def test_report():
    text = 'date,category,amount\n1 May,Food,12.50\n2 May,Rent,"1,200.00"\n3 May,food,7.50\n'
    assert report(read_csv(text)) == "rent: 1,200.00\nfood: 20.00"
