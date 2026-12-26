import pytest

from sheet import Sheet
from sheet.errors import SheetError


@pytest.fixture
def sheet():
    sheet = Sheet()
    sheet.set("A1", 2)
    sheet.set("A2", 3)
    return sheet


def test_formulas(sheet):
    sheet.set("B1", "=A1 + A2*(A1-1)")
    assert sheet.get("B1") == 5
    sheet.set("B2", "=SUM(A1:A3)*2")
    assert sheet.get("B2") == 10


def test_changes_reach_other_cells(sheet):
    sheet.set("B1", "=A1+A2")
    sheet.set("C1", "=B1*10")
    sheet.set("A1", 7)
    assert (sheet.get("B1"), sheet.get("C1")) == (10, 100)


def test_a_formula_can_be_replaced(sheet):
    sheet.set("B1", "=A1")
    sheet.set("B1", "=A2")
    sheet.set("A1", "=B1")
    assert sheet.get("A1") == 3


def test_circles_are_refused(sheet):
    sheet.set("B1", "=A1")
    with pytest.raises(SheetError):
        sheet.set("A1", "=B1")
    assert sheet.get("A1") == 2


@pytest.mark.parametrize("formula", ["=", "=1+", "=(1", "=1 2", "=a1", "=SUM(A1:B2)"])
def test_bad_formulas(sheet, formula):
    with pytest.raises(SheetError):
        sheet.set("C1", formula)
