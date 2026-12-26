"""What a model provider looks like to the rest of the code."""

from typing import Any, Literal, Protocol

from pydantic import BaseModel


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    text: str


class Reply(BaseModel):
    text: str
    input_tokens: int
    output_tokens: int  # includes thinking tokens, which are billed as output
    latency_seconds: float  # the successful request only
    waited_seconds: float = 0  # pauses for rate limits, failed attempts and backoff
    raw: dict[str, Any]


class Provider(Protocol):
    model: str
    is_fake: bool

    def complete(self, messages: list[Message]) -> Reply: ...


class RunPaused(Exception):
    """The run must stop for now (call cap or API trouble). It is not an agent failure."""
