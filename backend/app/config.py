from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import BaseModel
from dotenv import load_dotenv
import os


ROOT_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = ROOT_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
GENERATED_PROJECTS_DIR = ROOT_DIR / "generated_projects"

load_dotenv(ROOT_DIR / ".env")
load_dotenv(PROJECT_ROOT / ".env")


class Settings(BaseModel):
    app_name: str = "JobWinner API"
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    anthropic_api_key: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    deepseek_api_key: Optional[str] = os.getenv("DEEPSEEK_API_KEY")
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    kimi_api_key: Optional[str] = os.getenv("KIMI_API_KEY")
    kimi_model: str = os.getenv("KIMI_MODEL", "moonshot-v1-8k")
    kimi_base_url: str = os.getenv("KIMI_BASE_URL", "https://api.moonshot.cn/v1")
    gemini_api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
    gemini_base_url: str = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
    request_timeout_seconds: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "300"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    GENERATED_PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
