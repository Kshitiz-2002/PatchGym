import pytest

from cookbook.book import Cookbook
from cookbook.recipe import Ingredient, Recipe


@pytest.fixture
def book():
    book = Cookbook()
    book.add(Recipe("Pancakes", 4, [Ingredient("flour", 200, "g"), Ingredient("eggs", 2)]))
    book.add(Recipe("Omelette", 1, [Ingredient("eggs", 3)]))
    return book


def test_show(book):
    assert book.show("pancakes") == ["200 g flour", "2 eggs"]


def test_show_for_more_people(book):
    assert book.show("Pancakes", 8) == ["400 g flour", "4 eggs"]


def test_shopping_list(book):
    totals = book.shopping_list({"Pancakes": 2, "Omelette": 2})
    assert totals == {("flour", "g"): 100, ("eggs", ""): 7}


def test_servings_must_be_positive():
    with pytest.raises(ValueError):
        Recipe("Air", 0)
