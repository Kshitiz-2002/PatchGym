"""Keeps subscriptions, grouped by topic and sorted by priority."""

from collections.abc import Callable
from dataclasses import dataclass

from bus.events import Event

Handler = Callable[[Event], None]


@dataclass(frozen=True)
class Subscription:
    number: int
    topic: str
    handler: Handler
    priority: int
    once: bool


class Registry:
    def __init__(self) -> None:
        self._by_topic: dict[str, list[Subscription]] = {}
        self._next_number = 1

    def add(self, topic: str, handler: Handler, priority: int, once: bool) -> Subscription:
        subscription = Subscription(self._next_number, topic, handler, priority, once)
        self._next_number += 1
        group = self._by_topic.setdefault(topic, [])
        group.append(subscription)
        # High priority first, then in order of registration.
        group.sort(key=lambda item: (-item.priority, item.number))
        return subscription

    def remove(self, subscription: Subscription) -> bool:
        group = self._by_topic.get(subscription.topic, [])
        if subscription not in group:
            return False
        group.remove(subscription)
        return True

    def matching(self, topic: str) -> list[Subscription]:
        """Subscriptions for this topic, in the order in which they must be called."""
        return self._by_topic.get(topic, [])

    def count(self, topic: str) -> int:
        return len(self._by_topic.get(topic, []))
