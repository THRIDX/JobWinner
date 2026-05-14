from __future__ import annotations

from types import SimpleNamespace

import httpx
import pytest
from openai import BadRequestError

from app.services import llm_clients


def _fake_response(text: str) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def _bad_request(message: str) -> BadRequestError:
    request = httpx.Request("POST", "https://example.invalid/chat/completions")
    response = httpx.Response(400, request=request)
    return BadRequestError(message=message, response=response, body={"error": {"message": message}})


class _FakeCompletions:
    def __init__(self, outcomes):
        self._outcomes = list(outcomes)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class _FakeOpenAIClient:
    def __init__(self, outcomes, client_kwargs):
        self.client_kwargs = client_kwargs
        self.chat = SimpleNamespace(completions=_FakeCompletions(outcomes))


class _OpenAIFactory:
    def __init__(self, per_client_outcomes):
        self._queue = list(per_client_outcomes)
        self.instances = []

    def __call__(self, **kwargs):
        outcomes = self._queue.pop(0)
        client = _FakeOpenAIClient(outcomes, kwargs)
        self.instances.append(client)
        return client


def test_kimi_k2_uses_temperature_one(monkeypatch) -> None:
    registry = llm_clients.LLMClientRegistry()
    registry.settings = SimpleNamespace(
        request_timeout_seconds=30,
        kimi_api_key="test-key",
        kimi_base_url="https://api.moonshot.cn/v1",
        kimi_model="kimi-k2.5",
    )
    factory = _OpenAIFactory([[_fake_response("OK")]])
    monkeypatch.setattr(llm_clients, "OpenAI", factory)

    result = registry.generate("kimi", "sys", "user")

    assert result.content == "OK"
    calls = factory.instances[0].chat.completions.calls
    assert calls[0]["temperature"] == 1.0


def test_temperature_error_retries_without_temperature(monkeypatch) -> None:
    registry = llm_clients.LLMClientRegistry()
    registry.settings = SimpleNamespace(
        request_timeout_seconds=30,
        deepseek_api_key="test-key",
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-chat",
    )
    factory = _OpenAIFactory([[_bad_request("invalid temperature"), _fake_response("OK")]])
    monkeypatch.setattr(llm_clients, "OpenAI", factory)

    result = registry.generate("deepseek", "sys", "user")

    assert result.content == "OK"
    calls = factory.instances[0].chat.completions.calls
    assert calls[0]["temperature"] == 0.3
    assert "temperature" not in calls[1]


def test_non_temperature_error_does_not_retry(monkeypatch) -> None:
    registry = llm_clients.LLMClientRegistry()
    registry.settings = SimpleNamespace(
        request_timeout_seconds=30,
        deepseek_api_key="test-key",
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-chat",
    )
    factory = _OpenAIFactory([[_bad_request("invalid model"), _fake_response("SHOULD_NOT_RUN")]])
    monkeypatch.setattr(llm_clients, "OpenAI", factory)

    with pytest.raises(BadRequestError):
        registry.generate("deepseek", "sys", "user")

    calls = factory.instances[0].chat.completions.calls
    assert len(calls) == 1
