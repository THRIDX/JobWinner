from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import List
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from app.models import ExtractJdFromUrlResponse, ProviderName
from app.services.llm_clients import LLMClientRegistry
from app.services.pdf_service import extract_text_from_pdf_bytes


JD_EXTRACTION_SYSTEM_PROMPT = """You extract job-description content from scraped webpages.
Keep only candidate-relevant parts:
- responsibilities
- requirements/qualifications
- preferred skills
- location/work mode/experience level

Remove navigation/footer/legal/privacy/ads/recommendations.
Output plain text only. Do not output JSON or markdown tables.
If the page is not a job post, say: UNABLE_TO_IDENTIFY_JOB_DESCRIPTION.
"""

MAX_DOWNLOAD_BYTES = 2 * 1024 * 1024
MAX_PROMPT_CHARS = 15000
FETCH_TIMEOUT_SECONDS = 20


@dataclass
class FetchedContent:
    source_url: str
    content_type: str
    title: str
    text: str


class _VisibleTextParser(HTMLParser):
    _SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe"}
    _BLOCK_TAGS = {"p", "div", "section", "article", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_title = False
        self._title_parts: list[str] = []
        self._parts: list[str] = []

    @property
    def title(self) -> str:
        return _normalize_text(" ".join(self._title_parts), max_chars=240)

    @property
    def text(self) -> str:
        return _normalize_text("".join(self._parts))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower_tag = tag.lower()
        if lower_tag in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if lower_tag == "title":
            self._in_title = True
        if lower_tag in self._BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        lower_tag = tag.lower()
        if lower_tag in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if lower_tag == "title":
            self._in_title = False
        if lower_tag in self._BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self._title_parts.append(data)
            return
        self._parts.append(data)


def _normalize_text(text: str, max_chars: int = 120000) -> str:
    compact = text.replace("\r", "\n")
    compact = re.sub(r"[ \t\f\v]+", " ", compact)
    compact = re.sub(r"\n{3,}", "\n\n", compact)
    compact = "\n".join(line.strip() for line in compact.splitlines())
    compact = re.sub(r"\n{3,}", "\n\n", compact).strip()
    if len(compact) > max_chars:
        return compact[:max_chars]
    return compact


def _is_blocked_ip(ip_text: str) -> bool:
    ip = ipaddress.ip_address(ip_text)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _validate_url_for_fetch(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("URL must start with http:// or https://.")
    if not parsed.hostname:
        raise ValueError("URL is missing hostname.")
    if parsed.username or parsed.password:
        raise ValueError("URL containing credentials is not allowed.")

    host = parsed.hostname.lower()
    if host in {"localhost", "localhost.localdomain"}:
        raise ValueError("Localhost URL is not allowed.")

    try:
        addr_infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Cannot resolve hostname: {host}") from exc

    if not addr_infos:
        raise ValueError(f"Cannot resolve hostname: {host}")

    for info in addr_infos:
        ip_text = info[4][0]
        if _is_blocked_ip(ip_text):
            raise ValueError("Private or local network addresses are not allowed.")

    return parsed.geturl()


def _extract_text_from_html_bytes(content: bytes, charset: str | None) -> tuple[str, str]:
    encoding = (charset or "").strip() or "utf-8"
    try:
        html = content.decode(encoding, errors="replace")
    except LookupError:
        html = content.decode("utf-8", errors="replace")
    parser = _VisibleTextParser()
    parser.feed(html)
    parser.close()
    return parser.text, parser.title


def _fetch_content_from_url(url: str) -> FetchedContent:
    safe_url = _validate_url_for_fetch(url)
    request = Request(
        safe_url,
        headers={
            "User-Agent": "JobWinner/0.1",
            "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.5",
        },
    )

    try:
        with urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
            content_type = response.headers.get_content_type()
            content_charset = response.headers.get_content_charset()
            content = response.read(MAX_DOWNLOAD_BYTES + 1)
            final_url = response.geturl()
    except HTTPError as exc:
        raise ValueError(f"Failed to fetch URL (HTTP {exc.code}).") from exc
    except URLError as exc:
        raise ValueError(f"Failed to fetch URL: {exc.reason}") from exc
    except TimeoutError as exc:
        raise ValueError("Fetching URL timed out.") from exc

    if len(content) > MAX_DOWNLOAD_BYTES:
        raise ValueError("Page is too large. Limit is 2MB.")

    _validate_url_for_fetch(final_url)

    if content_type == "application/pdf" or final_url.lower().endswith(".pdf"):
        text, _pages = extract_text_from_pdf_bytes(content)
        normalized = _normalize_text(text)
        title = urlparse(final_url).path.rsplit("/", 1)[-1] or "PDF"
        return FetchedContent(source_url=final_url, content_type=content_type, title=title, text=normalized)

    text, title = _extract_text_from_html_bytes(content, content_charset)
    return FetchedContent(
        source_url=final_url,
        content_type=content_type,
        title=title or "Untitled Page",
        text=text,
    )


def _build_extraction_prompt(source_url: str, title: str, page_text: str) -> str:
    trimmed = page_text[:MAX_PROMPT_CHARS]
    return f"""
Please extract the job description from this webpage text.
Preserve factual details and keep the wording concise.

Source URL: {source_url}
Page title: {title}

Webpage text:
{trimmed}
""".strip()


def extract_jd_from_url(
    url: str,
    providers: List[ProviderName] | None = None,
) -> ExtractJdFromUrlResponse:
    fetched = _fetch_content_from_url(url)
    if len(fetched.text) < 60:
        raise ValueError("Fetched page text is too short. Please provide a direct job posting URL.")

    registry = LLMClientRegistry()
    active_providers = registry.resolve_provider_list(providers)
    if not active_providers:
        raise ValueError("No configured providers found. Please set API keys in .env.")

    chosen_provider = active_providers[0]
    result = registry.generate(
        chosen_provider,
        JD_EXTRACTION_SYSTEM_PROMPT,
        _build_extraction_prompt(fetched.source_url, fetched.title, fetched.text),
    )

    extracted_text = result.content.strip()
    if not extracted_text:
        raise ValueError("Model returned empty extraction result.")
    if "UNABLE_TO_IDENTIFY_JOB_DESCRIPTION" in extracted_text:
        raise ValueError("Could not identify job description from this page.")

    return ExtractJdFromUrlResponse(
        source_url=fetched.source_url,
        page_title=fetched.title,
        fetched_characters=len(fetched.text),
        provider=result.provider,
        model=result.model,
        text=extracted_text,
    )
