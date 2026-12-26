"""Converts a recipe to a different number of servings."""

from cookbook.recipe import Recipe


def scale(recipe: Recipe, servings: int) -> Recipe:
    """The same recipe for `servings` people."""
    factor = servings / recipe.servings
    scaled = Recipe(recipe.title, servings, list(recipe.ingredients))
    for ingredient in scaled.ingredients:
        ingredient.amount = round(ingredient.amount * factor, 2)
    return scaled
