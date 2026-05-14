from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, List, cast

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.llm_clients import LLMClientRegistry
from app.models import ProviderName


def _clip(text: str, limit: int = 120) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


def _ordered_or_filtered(configured: Iterable[str], only: List[str] | None) -> List[str]:
    items = list(configured)
    if not only:
        return items
    wanted = {name.strip().lower() for name in only}
    return [name for name in items if name in wanted]


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test configured LLM providers.")
    parser.add_argument(
        "--provider",
        action="append",
        help="Provider name to test (repeatable): openai/anthropic/deepseek/kimi/gemini",
    )
    args = parser.parse_args()

    registry = LLMClientRegistry()
    configured = registry.configured_providers()
    providers = _ordered_or_filtered(configured.keys(), args.provider)

    if not providers:
        print("No providers to test. Ensure API keys are set in .env.", file=sys.stderr)
        return 2

    print("Testing providers:", ", ".join(providers))
    print()

    failures = 0
    for provider in providers:
        provider_name = cast(ProviderName, provider)
        model = configured[provider]
        print(f"[{provider}] model={model}")
        try:
            result = registry.generate(
                provider=provider_name,
                system_prompt="You are a test assistant.",
                user_prompt="Reply with exactly: OK",
                model_override=model,
            )
            print(f"  PASS  content={_clip(result.content)!r}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"  FAIL  {type(exc).__name__}: {_clip(str(exc), 220)}")
        print()

    if failures:
        print(f"Done: {failures} provider(s) failed.")
        return 1
    print("Done: all provider tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
