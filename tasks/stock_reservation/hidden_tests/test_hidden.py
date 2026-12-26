import pytest

from shop.service import OrderService
from shop.stock import OutOfStock, Stock


@pytest.fixture
def stock():
    return Stock({"lamp": 4, "chair": 3, "table": 1})


def left(stock):
    return [stock.available(item) for item in ("lamp", "chair", "table")]


def test_a_refused_order_reserves_nothing(stock):
    with pytest.raises(OutOfStock, match="not enough chair"):
        OrderService(stock).place([("lamp", 2), ("chair", 5)])
    assert left(stock) == [4, 3, 1]


def test_the_same_item_on_two_lines(stock):
    with pytest.raises(OutOfStock):
        OrderService(stock).place([("lamp", 3), ("table", 1), ("lamp", 2)])
    assert left(stock) == [4, 3, 1]


def test_an_order_refused_for_a_bad_count_reserves_nothing(stock):
    with pytest.raises(ValueError):
        OrderService(stock).place([("lamp", 1), ("chair", 0)])
    assert left(stock) == [4, 3, 1]


def test_other_orders_keep_their_reservation(stock):
    service = OrderService(stock)
    kept = service.place([("lamp", 1), ("table", 1)])
    with pytest.raises(OutOfStock):
        service.place([("lamp", 1), ("table", 1)])
    assert left(stock) == [3, 3, 0]
    service.ship(kept.number)
    assert left(stock) == [3, 3, 0]


def test_accepted_orders_still_reserve(stock):
    OrderService(stock).place([("lamp", 4), ("chair", 3)])
    assert left(stock) == [0, 0, 1]
