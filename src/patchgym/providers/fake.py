"""A provider that replays scripted replies. Nothing it produces is a real result."""

from patchgym.providers.base import Message, Reply


class FakeProvider:
    model = "fake"
    is_fake = True

    def __init__(self, script: list[str]) -> None:
        self.script = list(script)
        self.seen: list[list[Message]] = []

    def complete(self, messages: list[Message]) -> Reply:
        self.seen.append(list(messages))
        if not self.script:
            raise AssertionError("The fake provider's script is too short")
        text = self.script.pop(0)
        # Roughly four characters per token, so that token limits can be exercised.
        return Reply(
            text=text,
            input_tokens=sum(len(message.text) for message in messages) // 4,
            output_tokens=len(text) // 4 + 1,
            latency_seconds=0.0,
            raw={"fake": True, "text": text},
        )
