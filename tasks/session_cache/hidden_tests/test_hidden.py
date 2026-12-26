import pytest

from cache import SessionCache


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


def test_expired_entries_go_before_live_ones(clock):
    cache = SessionCache(3, 30, clock)
    cache.set("kiosk", "k", lifetime=600)
    cache.set("a", 1)
    cache.set("b", 2)
    clock.now = 60
    cache.set("new", 3)
    assert cache.get("kiosk") == "k"
    assert cache.get("new") == 3


def test_removing_expired_entries_is_not_an_eviction(clock):
    cache = SessionCache(2, 30, clock)
    cache.set("a", 1)
    cache.set("b", 2)
    clock.now = 60
    cache.set("c", 3)
    cache.set("d", 4)
    assert cache.stats.evicted == 0
    assert (cache.get("c"), cache.get("d")) == (3, 4)


def test_one_expired_entry_makes_room_for_one_new_entry(clock):
    cache = SessionCache(3, 100, clock)
    cache.set("a", 1)
    cache.set("short", 0, lifetime=5)
    cache.set("b", 2)
    clock.now = 10
    cache.set("c", 3)
    assert [cache.get(key) for key in "abc"] == [1, 2, 3]
    cache.set("d", 4)
    assert [cache.get(key) for key in "abcd"] == [None, 2, 3, 4]
    assert cache.stats.evicted == 1


def test_live_entries_are_still_evicted_in_order_of_use(clock):
    cache = SessionCache(2, 30, clock)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.get("a")
    cache.set("c", 3)
    assert [cache.get(key) for key in "abc"] == [1, None, 3]


def test_updating_a_key_evicts_nothing(clock):
    cache = SessionCache(2, 30, clock)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("a", 9)
    assert (cache.get("a"), cache.get("b")) == (9, 2)
    assert cache.stats.evicted == 0
