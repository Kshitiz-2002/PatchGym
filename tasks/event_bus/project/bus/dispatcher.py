"""Publishes events to subscribers."""

from typing import Any

from bus.events import Event
from bus.registry import Handler, Registry, Subscription


class Dispatcher:
    def __init__(self) -> None:
        self._registry = Registry()
        self.errors: list[tuple[Event, Exception]] = []

    def on(self, topic: str, handler: Handler, priority: int = 0) -> Subscription:
        return self._registry.add(topic, handler, priority, once=False)

    def once(self, topic: str, handler: Handler, priority: int = 0) -> Subscription:
        """Call the handler for the next event only."""
        return self._registry.add(topic, handler, priority, once=True)

    def off(self, subscription: Subscription) -> bool:
        return self._registry.remove(subscription)

    def subscribers(self, topic: str) -> int:
        return self._registry.count(topic)

    def emit(self, topic: str, **data: Any) -> int:
        """Call every subscriber and return how many were called.

        A handler that raises does not stop the others. Its error is kept in `errors`.
        """
        event = Event(topic, data)
        called = 0
        for subscription in self._registry.matching(topic):
            if subscription.once:
                self._registry.remove(subscription)
            try:
                subscription.handler(event)
            except Exception as error:
                self.errors.append((event, error))
            called += 1
        return called
