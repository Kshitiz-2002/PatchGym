from bus import Dispatcher


def test_handlers_after_a_one_time_handler_are_called():
    seen = []
    bus = Dispatcher()
    bus.once("user.signup", lambda event: seen.append("chat"))
    bus.on("user.signup", lambda event: seen.append("counter"))
    bus.on("user.signup", lambda event: seen.append("mail"))
    assert bus.emit("user.signup") == 3
    assert seen == ["chat", "counter", "mail"]
    seen.clear()
    assert bus.emit("user.signup") == 2
    assert seen == ["counter", "mail"]


def test_several_one_time_handlers_in_a_row():
    seen = []
    bus = Dispatcher()
    for name in "abcd":
        bus.once("x", lambda event, name=name: seen.append(name))
    bus.emit("x")
    assert seen == ["a", "b", "c", "d"]
    assert bus.subscribers("x") == 0


def test_a_handler_may_unsubscribe_itself():
    seen = []
    bus = Dispatcher()

    def leave(event):
        seen.append("leaver")
        bus.off(subscription)

    subscription = bus.on("x", leave)
    bus.on("x", lambda event: seen.append("stays"))
    bus.emit("x")
    bus.emit("x")
    assert seen == ["leaver", "stays", "stays"]


def test_once_is_not_called_again_when_its_handler_emits():
    seen = []
    bus = Dispatcher()

    def handler(event):
        seen.append(event.data["n"])
        if event.data["n"] < 3:
            bus.emit("x", n=event.data["n"] + 1)

    bus.once("x", handler)
    bus.emit("x", n=1)
    assert seen == [1]


def test_priority_still_decides_the_order():
    seen = []
    bus = Dispatcher()
    bus.on("x", lambda event: seen.append("low"), priority=-1)
    bus.on("x", lambda event: seen.append("high"), priority=1)
    bus.emit("x")
    assert seen == ["high", "low"]
