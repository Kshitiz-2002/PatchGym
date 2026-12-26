"""An invoice with an optional discount on the whole order."""

from dataclasses import dataclass, field

from billing.discount import spread
from billing.money import percent_of


@dataclass(frozen=True)
class Line:
    text: str
    group: str
    cents: int


@dataclass
class Invoice:
    lines: list[Line] = field(default_factory=list)
    discount_percent: int = 0

    def __post_init__(self) -> None:
        if not 0 <= self.discount_percent <= 100:
            raise ValueError("the discount must be between 0 and 100 percent")

    def subtotal(self) -> int:
        return sum(line.cents for line in self.lines)

    def discount(self) -> int:
        """The discount on the whole order, rounded once."""
        return percent_of(self.subtotal(), self.discount_percent)

    def total(self) -> int:
        """What the customer pays."""
        return self.subtotal() - self.discount()

    def line_discounts(self) -> list[int]:
        """The part of the discount that belongs to each line."""
        return spread(self.discount(), [line.cents for line in self.lines])
