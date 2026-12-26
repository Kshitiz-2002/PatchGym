import pytest

from sheet import Sheet
from sheet.errors import SheetError


def test_a_total_that_uses_a_cell_directly_and_indirectly():
    sheet = Sheet()
    sheet.set("B1", 100)
    sheet.set("B2", "=B1*2")
    sheet.set("B3", "=B2+10")
    sheet.set("A1", "=B1+B3")
    assert sheet.get("A1") == 310
    sheet.set("B1", 200)
    assert [sheet.get(cell) for cell in ("B2", "B3", "A1")] == [400, 410, 610]


def test_cells_below_the_total_are_right_too():
    sheet = Sheet()
    sheet.set("D1", 1)
    sheet.set("C1", "=D1+1")
    sheet.set("C2", "=C1+1")
    sheet.set("B1", "=D1+C2")
    sheet.set("A1", "=B1+C1")
    sheet.set("A2", "=SUM(B1:B1)+A1")
    sheet.set("D1", 10)
    assert [sheet.get(cell) for cell in ("C1", "C2", "B1", "A1", "A2")] == [11, 12, 22, 33, 55]


def test_long_chain_with_a_shortcut_at_every_step():
    sheet = Sheet()
    sheet.set("Z9", 1)
    names = ["Y1", "A5", "X2", "B4", "W3", "C1"]
    previous = "Z9"
    for name in names:
        sheet.set(name, f"={previous}+Z9")
        previous = name
    sheet.set("Z9", 2)
    assert [sheet.get(name) for name in names] == [4, 6, 8, 10, 12, 14]


def test_replacing_a_formula_updates_everything_that_uses_it():
    sheet = Sheet()
    sheet.set("C1", 1)
    sheet.set("B1", "=C1")
    sheet.set("B2", "=B1+1")
    sheet.set("A1", "=B1+B2")
    sheet.set("B1", "=C1+4")
    assert (sheet.get("B2"), sheet.get("A1")) == (6, 11)


def test_a_simple_total_still_works():
    sheet = Sheet()
    sheet.set("A1", "=SUM(B1:B3)")
    for row in (1, 2, 3):
        sheet.set(f"B{row}", row)
    assert sheet.get("A1") == 6


def test_circles_are_still_refused():
    sheet = Sheet()
    sheet.set("A1", "=B1")
    sheet.set("B1", "=C1")
    with pytest.raises(SheetError):
        sheet.set("C1", "=A1+1")
    with pytest.raises(SheetError):
        sheet.set("D1", "=D1")
