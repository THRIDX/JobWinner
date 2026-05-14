from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List

from anthropic import Anthropic
from openai import BadRequestError, OpenAI

from app.config import get_settings
from app.models import ProviderCatalogItem, ProviderName


@dataclass
class LLMResult:
    provider: ProviderName
    model: str
    content: str


class LLMClientRegistry:
    def __init__(self) -> None:
        self.settings = get_settings()

    def configured_providers(self) -> Dict[ProviderName, str]:
        providers: Dict[ProviderName, str] = {}
        if self.settings.openai_api_key:
            providers["openai"] = self.settings.openai_model
        if self.settings.anthropic_api_key:
            providers["anthropic"] = self.settings.anthropic_model
        if self.settings.deepseek_api_key:
            providers["deepseek"] = self.settings.deepseek_model
        if self.settings.kimi_api_key:
            providers["kimi"] = self.settings.kimi_model
        if self.settings.gemini_api_key:
            providers["gemini"] = self.settings.gemini_model
        return providers

    def resolve_provider_list(self, providers: List[ProviderName] | None) -> List[ProviderName]:
        configured = self.configured_providers()
        if providers:
            return [name for name in providers if name in configured]
        return list(configured.keys())

    def generate(
        self,
        provider: ProviderName,
        system_prompt: str,
        user_prompt: str,
        model_override: str | None = None,
    ) -> LLMResult:
        if provider == "openai":
            return self._call_openai(system_prompt, user_prompt, model_override)
        if provider == "anthropic":
            return self._call_anthropic(system_prompt, user_prompt, model_override)
        if provider == "deepseek":
            return self._call_deepseek(system_prompt, user_prompt, model_override)
        if provider == "kimi":
            return self._call_kimi(system_prompt, user_prompt, model_override)
        if provider == "gemini":
            return self._call_gemini(system_prompt, user_prompt, model_override)
        raise ValueError(f"Unsupported provider: {provider}")

    def batch_generate(
        self,
        providers: Iterable[ProviderName],
        system_prompt: str,
        user_prompt: str,
    ) -> List[LLMResult]:
        results: List[LLMResult] = []
        for provider in providers:
            try:
                results.append(self.generate(provider, system_prompt, user_prompt))
            except Exception as exc:  # noqa: BLE001
                results.append(
                    LLMResult(
                        provider=provider,
                        model=self._model_for(provider),
                        content=f"Provider call failed: {exc}",
                    )
                )
        return results

    def _model_for(self, provider: ProviderName) -> str:
        if provider == "openai":
            return self.settings.openai_model
        if provider == "anthropic":
            return self.settings.anthropic_model
        if provider == "deepseek":
            return self.settings.deepseek_model
        if provider == "kimi":
            return self.settings.kimi_model
        return self.settings.gemini_model

    def _call_openai(self, system_prompt: str, user_prompt: str, model_override: str | None = None) -> LLMResult:
        model = model_override or self.settings.openai_model
        return self._call_openai_compatible(
            provider="openai",
            api_key=self.settings.openai_api_key,
            base_url=None,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    def _call_deepseek(self, system_prompt: str, user_prompt: str, model_override: str | None = None) -> LLMResult:
        model = model_override or self.settings.deepseek_model
        return self._call_openai_compatible(
            provider="deepseek",
            api_key=self.settings.deepseek_api_key,
            base_url=self.settings.deepseek_base_url,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    def _call_anthropic(self, system_prompt: str, user_prompt: str, model_override: str | None = None) -> LLMResult:
        model = model_override or self.settings.anthropic_model
        client = Anthropic(
            api_key=self.settings.anthropic_api_key,
            timeout=self._effective_timeout_seconds("anthropic"),
        )
        response = client.messages.create(
            model=model,
            max_tokens=3200,
            temperature=0.3,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text_chunks = [block.text for block in response.content if getattr(block, "type", "") == "text"]
        content = "\n".join(text_chunks)
        return LLMResult(provider="anthropic", model=model, content=content)

    def _call_kimi(self, system_prompt: str, user_prompt: str, model_override: str | None = None) -> LLMResult:
        model = model_override or self.settings.kimi_model
        return self._call_openai_compatible(
            provider="kimi",
            api_key=self.settings.kimi_api_key,
            base_url=self.settings.kimi_base_url,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    def _call_gemini(self, system_prompt: str, user_prompt: str, model_override: str | None = None) -> LLMResult:
        model = model_override or self.settings.gemini_model
        return self._call_openai_compatible(
            provider="gemini",
            api_key=self.settings.gemini_api_key,
            base_url=self.settings.gemini_base_url,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    def _call_openai_compatible(
        self,
        provider: ProviderName,
        api_key: str | None,
        base_url: str | None,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> LLMResult:
        timeout_seconds = self._effective_timeout_seconds(provider)
        client_kwargs = {
            "api_key": api_key,
            "timeout": timeout_seconds,
        }
        if base_url:
            client_kwargs["base_url"] = base_url
        client = OpenAI(**client_kwargs)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        last_error: Exception | None = None
        for temperature in self._temperature_candidates(provider, model):
            request_kwargs = {
                "model": model,
                "messages": messages,
            }
            if temperature is not None:
                request_kwargs["temperature"] = temperature
            try:
                response = client.chat.completions.create(**request_kwargs)
                content = response.choices[0].message.content or ""
                return LLMResult(provider=provider, model=model, content=content)
            except BadRequestError as exc:
                # Some OpenAI-compatible models reject custom temperatures.
                if not self._is_temperature_error(exc):
                    raise
                last_error = exc
                if temperature is None:
                    raise
        if last_error:
            raise last_error
        raise RuntimeError("Provider call failed with unsupported temperature settings.")

    def _temperature_candidates(self, provider: ProviderName, model: str) -> List[float | None]:
        normalized = model.lower()
        if provider == "kimi" and normalized.startswith("kimi-k2"):
            return [1.0, None]
        return [0.3, None]

    @staticmethod
    def _is_temperature_error(exc: BadRequestError) -> bool:
        return "temperature" in str(exc).lower()

    def _effective_timeout_seconds(self, _provider: ProviderName) -> int:
        # Multi-agent workflow runs 4 sequential model calls and some providers
        # need longer than 90s for a single step on large prompts.
        return max(self.settings.request_timeout_seconds, 300)

    def provider_catalog(self) -> List[ProviderCatalogItem]:
        configured = self.configured_providers()
        return [
            ProviderCatalogItem(
                provider="openai",
                configured="openai" in configured,
                current_model=self.settings.openai_model,
                recommended_models=["gpt-5-mini", "gpt-4.1-mini", "gpt-4o-mini"],
                env_api_key="OPENAI_API_KEY",
                env_model="OPENAI_MODEL",
            ),
            ProviderCatalogItem(
                provider="anthropic",
                configured="anthropic" in configured,
                current_model=self.settings.anthropic_model,
                recommended_models=["claude-3-7-sonnet-latest", "claude-3-5-sonnet-latest"],
                env_api_key="ANTHROPIC_API_KEY",
                env_model="ANTHROPIC_MODEL",
            ),
            ProviderCatalogItem(
                provider="deepseek",
                configured="deepseek" in configured,
                current_model=self.settings.deepseek_model,
                recommended_models=["deepseek-chat", "deepseek-reasoner"],
                env_api_key="DEEPSEEK_API_KEY",
                env_model="DEEPSEEK_MODEL",
                env_base_url="DEEPSEEK_BASE_URL",
            ),
            ProviderCatalogItem(
                provider="kimi",
                configured="kimi" in configured,
                current_model=self.settings.kimi_model,
                recommended_models=["moonshot-v1-8k", "moonshot-v1-32k"],
                env_api_key="KIMI_API_KEY",
                env_model="KIMI_MODEL",
                env_base_url="KIMI_BASE_URL",
            ),
            ProviderCatalogItem(
                provider="gemini",
                configured="gemini" in configured,
                current_model=self.settings.gemini_model,
                recommended_models=["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
                env_api_key="GEMINI_API_KEY",
                env_model="GEMINI_MODEL",
                env_base_url="GEMINI_BASE_URL",
            ),
        ]
