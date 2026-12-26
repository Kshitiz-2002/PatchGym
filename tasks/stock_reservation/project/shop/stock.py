"""How many items are on the shelf and how many of them are promised to an order."""


class OutOfStock(Exception):
    pass


class Stock:
    def __init__(self, shelf: dict[str, int]) -> None:
        self._shelf = dict(shelf)
        self._reserved: dict[str, int] = {}

    def available(self, item: str) -> int:
        return self._shelf.get(item, 0) - self._reserved.get(item, 0)

    def reserve(self, item: str, count: int) -> None:
        if count < 1:
            raise ValueError("count must be at least 1")
        if count > self.available(item):
            raise OutOfStock(f"not enough {item}")
        self._reserved[item] = self._reserved.get(item, 0) + count

    def release(self, item: str, count: int) -> None:
        """Give up a reservation."""
        if count > self._reserved.get(item, 0):
            raise ValueError(f"{count} {item} are not reserved")
        self._reserved[item] -= count

    def ship(self, item: str, count: int) -> None:
        """Take reserved items off the shelf."""
        self.release(item, count)
        self._shelf[item] -= count
