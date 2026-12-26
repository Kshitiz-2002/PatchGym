"""The cookbook: finds recipes and builds shopping lists."""

from cookbook.recipe import Recipe
from cookbook.scaling import scale


class Cookbook:
    def __init__(self) -> None:
        self._recipes: dict[str, Recipe] = {}

    def add(self, recipe: Recipe) -> None:
        self._recipes[recipe.title.lower()] = recipe

    def show(self, title: str, servings: int | None = None) -> list[str]:
        """The ingredient lines, for the recipe's own number of servings by default."""
        recipe = self._recipes[title.lower()]
        if servings is not None:
            recipe = scale(recipe, servings)
        return [str(ingredient) for ingredient in recipe.ingredients]

    def shopping_list(self, plan: dict[str, int]) -> dict[tuple[str, str], float]:
        """Total amount per (name, unit) for a plan of title -> servings."""
        totals: dict[tuple[str, str], float] = {}
        for title, servings in plan.items():
            for item in scale(self._recipes[title.lower()], servings).ingredients:
                key = (item.name, item.unit)
                totals[key] = totals.get(key, 0) + item.amount
        return totals
