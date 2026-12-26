"""Gemini over plain HTTP. Runs on the host; the key never reaches a container."""

import json
import random
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

from patchgym.providers.base import Message, Reply, RunPaused

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
RETRY_STATUS = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 6
MAX_WAIT = 120.0


class DailyCallCap:
    """Counts every HTTP request in a file, so the cap also holds across restarts."""

    def __init__(self, path: Path, cap: int) -> None:
        self.path = path
        self.cap = cap

    def _today(self) -> str:
        # Google resets the quota at midnight Pacific time. UTC-8 is an hour off in summer.
        return (datetime.now(UTC) - timedelta(hours=8)).date().isoformat()

    def _counts(self) -> dict[str, int]:
        if not self.path.exists():
            return {}
        counts: dict[str, int] = json.loads(self.path.read_text(encoding="utf-8"))
        return counts

    def remaining(self) -> int:
        return self.cap - self._counts().get(self._today(), 0)

    def take(self) -> None:
        """Book one request, before it is sent."""
        if self.remaining() <= 0:
            raise RunPaused(f"DAILY_CALL_CAP of {self.cap} reached")
        counts = self._counts()
        counts[self._today()] = counts.get(self._today(), 0) + 1
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")


class GeminiProvider:
    is_fake = False

    def __init__(
        self,
        api_key: str,
        model: str,
        cap: DailyCallCap,
        temperature: float,
        max_output_tokens: int,
        seconds_between_calls: float = 0,
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.cap = cap
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self.seconds_between_calls = seconds_between_calls
        self.client = client or httpx.Client(timeout=120)
        self.sleep = sleep
        self.last_call = float("-inf")

    def complete(self, messages: list[Message]) -> Reply:
        body = self._body(messages)
        started = time.monotonic()
        problem = ""
        for attempt in range(MAX_ATTEMPTS):
            pause = self.last_call + self.seconds_between_calls - time.monotonic()
            if pause > 0:
                self.sleep(pause)
            self.cap.take()
            self.last_call = sent = time.monotonic()
            retry_after = 0.0
            try:
                response = self.client.post(
                    URL.format(model=self.model),
                    json=body,
                    headers={"x-goog-api-key": self.api_key},
                )
            except httpx.TransportError as error:
                problem = type(error).__name__
            else:
                if response.status_code == 200:
                    now = time.monotonic()
                    return read_reply(response.json(), now - sent, sent - started)
                problem = f"HTTP {response.status_code}: {response.text[:300]}"
                if response.status_code not in RETRY_STATUS:
                    raise RunPaused(f"Gemini refused the request. {problem}")
                header = response.headers.get("retry-after", "")
                retry_after = float(header) if header.isdigit() else 0.0
            if attempt + 1 < MAX_ATTEMPTS:
                backoff = 5 * 2**attempt + random.uniform(0, 2)
                self.sleep(min(max(backoff, retry_after), MAX_WAIT))
        raise RunPaused(f"Gemini still fails after {MAX_ATTEMPTS} attempts. {problem}")

    def _body(self, messages: list[Message]) -> dict[str, Any]:
        system = [{"text": message.text} for message in messages if message.role == "system"]
        contents = [
            {
                "role": "model" if message.role == "assistant" else "user",
                "parts": [{"text": message.text}],
            }
            for message in messages
            if message.role != "system"
        ]
        return {
            "systemInstruction": {"parts": system},
            "contents": contents,
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": self.max_output_tokens,
                "responseMimeType": "application/json",
            },
        }


def read_reply(data: dict[str, Any], latency: float, waited: float) -> Reply:
    """Pick text and token counts from a response. A blocked reply has empty text."""
    candidates = data.get("candidates") or [{}]
    parts = candidates[0].get("content", {}).get("parts", [])
    usage = data.get("usageMetadata", {})
    return Reply(
        text="".join(part.get("text", "") for part in parts if not part.get("thought")),
        input_tokens=usage.get("promptTokenCount", 0),
        output_tokens=usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0),
        latency_seconds=latency,
        waited_seconds=waited,
        raw=data,
    )
