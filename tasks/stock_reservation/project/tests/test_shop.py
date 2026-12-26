import pytest

from shop.service import OrderService
from shop.stock import OutOfStock, Stock


@pytest.fixture
def stock():
    return Stock({"lamp": 4, "chair": 3})


def test_place_and_cancel(stock):
    service = OrderService(stock)
    order = service.place([("lamp", 2), ("chair", 1)])
    assert (stock.available("lamp"), stock.available("chair")) == (2, 2)
    service.cancel(order.number)
    assert (stock.available("lamp"), stock.available("chair")) == (4, 3)


def test_ship(stock):
    service = OrderService(stock)
    order = service.place([("lamp", 2)])
    service.ship(order.number)
    assert stock.available("lamp") == 2
    with pytest.raises(ValueError):
        service.cancel(order.number)


def test_not_enough(stock):
    with pytest.raises(OutOfStock):
        OrderService(stock).place([("chair", 4)])


def test_empty_order(stock):
    with pytest.raises(ValueError):
        OrderService(stock).place([])
