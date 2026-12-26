"""The Gemini provider against a mock transport. No request leaves this machine."""

import json
from pathlib import Path

import httpx
import pytest

from patchgym.providers.base import Message, RunPaused
from patchgym.providers.gemini import MAX_ATTEMPTS, DailyCallCap, GeminiProvider

OK = {
    "candidates": [{"content": {"parts": [{"text": "hm", "thought": True}, {"text": "{}"}]}}],
    "usageMetadata": {
        "promptTokenCount": 10,
        "candidatesTokenCount": 2,
        "thoughtsTokenCount": 5,
    },
}
MESSAGES = [Message(role="system", text="rules"), Message(role="user", text="hi")]


def make(
    tmp_path: Path, answers: list[httpx.Response], cap: int = 100
) -> tuple[GeminiProvider, list[httpx.Request], list[float]]:
    requests: list[httpx.Request] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return answers[min(len(requests), len(answers)) - 1]

    provider = GeminiProvider(
        api_key="test-key",
        model="some-model",
        cap=DailyCallCap(tmp_path / "calls.json", cap),
        temperature=1.0,
        max_output_tokens=100,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=sleeps.append,
    )
    return provider, requests, sleeps


def test_a_normal_reply(tmp_path: Path) -> None:
    provider, requests, _ = make(tmp_path, [httpx.Response(200, json=OK)])
    reply = provider.complete(MESSAGES)
    assert (reply.text, reply.input_tokens, reply.output_tokens) == ("{}", 10, 7)
    assert "test-key" not in str(requests[0].url)
    body = json.loads(requests[0].content)
    assert body["systemInstruction"]["parts"] == [{"text": "rules"}]
    assert body["contents"] == [{"role": "user", "parts": [{"text": "hi"}]}]


@pytest.mark.parametrize("status", [429, 503])
def test_busy_answers_are_retried_with_growing_pauses(tmp_path: Path, status: int) -> None:
    busy = httpx.Response(status)
    provider, requests, sleeps = make(tmp_path, [busy, busy, httpx.Response(200, json=OK)])
    assert provider.complete(MESSAGES).text == "{}"
    assert len(requests) == 3
    assert 5 <= sleeps[0] < sleeps[1]
    assert provider.cap.remaining() == 97, "retries count towards the cap"


def test_retry_after_is_respected(tmp_path: Path) -> None:
    busy = httpx.Response(429, headers={"retry-after": "60"})
    provider, _, sleeps = make(tmp_path, [busy, httpx.Response(200, json=OK)])
    provider.complete(MESSAGES)
    assert sleeps == [60]


def test_it_gives_up_cleanly(tmp_path: Path) -> None:
    provider, requests, _ = make(tmp_path, [httpx.Response(503)])
    with pytest.raises(RunPaused, match="still fails"):
        provider.complete(MESSAGES)
    assert len(requests) == MAX_ATTEMPTS


def test_a_refused_request_is_not_retried(tmp_path: Path) -> None:
    provider, requests, _ = make(tmp_path, [httpx.Response(400, text="bad key")])
    with pytest.raises(RunPaused, match="refused"):
        provider.complete(MESSAGES)
    assert len(requests) == 1


def test_the_daily_cap_holds_across_restarts(tmp_path: Path) -> None:
    answers = [httpx.Response(200, json=OK)]
    first, _, _ = make(tmp_path, answers, cap=2)
    first.complete(MESSAGES)
    second, requests, _ = make(tmp_path, answers, cap=2)
    second.complete(MESSAGES)
    with pytest.raises(RunPaused, match="DAILY_CALL_CAP"):
        second.complete(MESSAGES)
    assert len(requests) == 1


def test_a_blocked_reply_has_empty_text(tmp_path: Path) -> None:
    provider, _, _ = make(tmp_path, [httpx.Response(200, json={"promptFeedback": {}})])
    assert provider.complete(MESSAGES).text == ""
