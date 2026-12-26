import pytest

from cache import SessionCache


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


def test_get_and_expire(clock):
    cache = SessionCache(2, 30, clock)
    cache.set("a", 1)
    clock.now = 29
    assert cache.get("a") == 1
    clock.now = 30
    assert cache.get("a") is None
    assert len(cache) == 0


def test_the_least_recently_used_entry_is_evicted(clock):
    cache = SessionCache(2, 30, clock)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.get("a")
    cache.set("c", 3)
    assert cache.get("b") is None
    assert (cache.get("a"), cache.get("c")) == (1, 3)
    assert cache.stats.evicted == 1


def test_hit_rate(clock):
    cache = SessionCache(2, 30, clock)
    cache.set("a", 1)
    cache.get("a")
    cache.get("x")
    assert cache.stats.hit_rate() == 0.5


def test_size_is_checked(clock):
    with pytest.raises(ValueError):
        SessionCache(0, 30, clock)
