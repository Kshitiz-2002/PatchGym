import pytest

from cookbook.book import Cookbook
from cookbook.recipe import Ingredient, Recipe
from cookbook.scaling import scale


@pytest.fixture
def book():
    book = Cookbook()
    book.add(Recipe("Pancakes", 4, [Ingredient("flour", 200, "g"), Ingredient("eggs", 2)]))
    return book


def test_the_original_is_unchanged_after_scaling(book):
    book.show("Pancakes", 8)
    assert book.show("Pancakes") == ["200 g flour", "2 eggs"]


def test_scaling_twice_gives_the_same_result(book):
    assert book.show("Pancakes", 8) == book.show("Pancakes", 8) == ["400 g flour", "4 eggs"]


def test_a_shopping_list_does_not_change_the_book(book):
    first = book.shopping_list({"Pancakes": 6})
    assert book.shopping_list({"Pancakes": 6}) == first
    assert book.show("Pancakes") == ["200 g flour", "2 eggs"]


def test_changing_the_scaled_recipe_leaves_the_original_alone():
    original = Recipe("Tea", 1, [Ingredient("water", 0.25, "l")])
    scaled = scale(original, 4)
    scaled.ingredients[0].name = "milk"
    assert original.ingredients == [Ingredient("water", 0.25, "l")]


def test_scaling_keeps_title_units_and_rounding():
    scaled = scale(Recipe("Tea", 3, [Ingredient("sugar", 10, "g")]), 1)
    assert scaled == Recipe("Tea", 1, [Ingredient("sugar", 3.33, "g")])
