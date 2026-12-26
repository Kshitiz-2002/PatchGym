from bus import Dispatcher


def test_handlers_get_the_event():
    seen = []
    bus = Dispatcher()
    bus.on("order.paid", lambda event: seen.append(event.data["id"]))
    assert bus.emit("order.paid", id=7) == 1
    assert bus.emit("order.shipped", id=8) == 0
    assert seen == [7]


def test_priority_order():
    seen = []
    bus = Dispatcher()
    bus.on("x", lambda event: seen.append("low"))
    bus.on("x", lambda event: seen.append("high"), priority=5)
    bus.emit("x")
    assert seen == ["high", "low"]


def test_once_is_called_once():
    seen = []
    bus = Dispatcher()
    bus.once("x", lambda event: seen.append(1))
    bus.emit("x")
    bus.emit("x")
    assert seen == [1]


def test_errors_do_not_stop_other_handlers():
    seen = []
    bus = Dispatcher()
    bus.on("x", lambda event: 1 / 0)
    bus.on("x", lambda event: seen.append(1))
    bus.emit("x")
    assert seen == [1]
    assert len(bus.errors) == 1


def test_off():
    bus = Dispatcher()
    subscription = bus.on("x", print)
    assert bus.off(subscription)
    assert not bus.off(subscription)
    assert bus.subscribers("x") == 0
