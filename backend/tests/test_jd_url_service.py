from types import SimpleNamespace

import pytest

from app.services import jd_url_service
from app.services.jd_url_service import FetchedContent, _extract_text_from_html_bytes, _validate_url_for_fetch


def test_extract_text_from_html_bytes() -> None:
    html = b"""
<html>
  <head><title>Backend Engineer</title><style>.x{display:none;}</style></head>
  <body>
    <nav>Home</nav>
    <h1>Senior Backend Engineer</h1>
    <p>Responsibilities: Build APIs.</p>
    <script>console.log('ignore')</script>
  </body>
</html>
"""
    text, title = _extract_text_from_html_bytes(html, "utf-8")
    assert title == "Backend Engineer"
    assert "Senior Backend Engineer" in text
    assert "Responsibilities: Build APIs." in text
    assert "console.log" not in text


def test_validate_url_for_fetch_rejects_localhost() -> None:
    with pytest.raises(ValueError):
        _validate_url_for_fetch("http://localhost/job")


def test_validate_url_for_fetch_rejects_private_ip() -> None:
    with pytest.raises(ValueError):
        _validate_url_for_fetch("http://127.0.0.1/job")


def test_extract_jd_from_url_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        jd_url_service,
        "_fetch_content_from_url",
        lambda _url: FetchedContent(
            source_url="https://example.com/jobs/1",
            content_type="text/html",
            title="Backend Engineer",
            text="Responsibilities: Build APIs.\nRequirements: Python, FastAPI, SQL.",
        ),
    )

    class FakeRegistry:
        def resolve_provider_list(self, providers):
            return providers or ["openai"]

        def generate(self, provider, system_prompt, user_prompt):
            assert provider == "openai"
            assert "Responsibilities" in user_prompt
            return SimpleNamespace(provider="openai", model="fake-model", content="JD extracted content")

    monkeypatch.setattr(jd_url_service, "LLMClientRegistry", FakeRegistry)

    result = jd_url_service.extract_jd_from_url("https://example.com/jobs/1", providers=["openai"])
    assert result.provider == "openai"
    assert result.model == "fake-model"
    assert result.text == "JD extracted content"


def test_extract_jd_from_url_model_reject(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        jd_url_service,
        "_fetch_content_from_url",
        lambda _url: FetchedContent(
            source_url="https://example.com/jobs/2",
            content_type="text/html",
            title="Some Page",
            text="This is a long non-job text." * 10,
        ),
    )

    class FakeRegistry:
        def resolve_provider_list(self, providers):
            return providers or ["openai"]

        def generate(self, provider, system_prompt, user_prompt):
            return SimpleNamespace(
                provider="openai",
                model="fake-model",
                content="UNABLE_TO_IDENTIFY_JOB_DESCRIPTION",
            )

    monkeypatch.setattr(jd_url_service, "LLMClientRegistry", FakeRegistry)

    with pytest.raises(ValueError):
        jd_url_service.extract_jd_from_url("https://example.com/jobs/2", providers=["openai"])
