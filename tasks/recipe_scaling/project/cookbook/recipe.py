"""Recipes and their ingredients."""

from dataclasses import dataclass, field


@dataclass
class Ingredient:
    name: str
    amount: float
    unit: str = ""

    def __str__(self) -> str:
        return " ".join(part for part in (f"{self.amount:g}", self.unit, self.name) if part)


@dataclass
class Recipe:
    title: str
    servings: int
    ingredients: list[Ingredient] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.servings < 1:
            raise ValueError("a recipe needs at least one serving")
