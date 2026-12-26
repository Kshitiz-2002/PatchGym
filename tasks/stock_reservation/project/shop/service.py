"""Places, ships and cancels orders."""

from shop.orders import Order
from shop.stock import Stock


class OrderService:
    def __init__(self, stock: Stock) -> None:
        self._stock = stock
        self._orders: dict[int, Order] = {}

    def place(self, lines: list[tuple[str, int]]) -> Order:
        """Reserve all lines. Raises OutOfStock or ValueError if the order is refused."""
        if not lines:
            raise ValueError("an order needs at least one line")
        for item, count in lines:
            self._stock.reserve(item, count)
        order = Order(len(self._orders) + 1, list(lines))
        self._orders[order.number] = order
        return order

    def cancel(self, number: int) -> None:
        order = self._open_order(number)
        for item, count in order.lines:
            self._stock.release(item, count)
        order.status = "cancelled"

    def ship(self, number: int) -> None:
        order = self._open_order(number)
        for item, count in order.lines:
            self._stock.ship(item, count)
        order.status = "shipped"

    def _open_order(self, number: int) -> Order:
        order = self._orders[number]
        if order.status != "placed":
            raise ValueError(f"order {number} is already {order.status}")
        return order
