"""Small environment-based settings module; never stores user content."""

import os
from pathlib import Path

from dotenv import load_dotenv


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(REPOSITORY_ROOT / ".env")


def _expanded_path(value: str) -> Path:
    return Path(value).expanduser().resolve()


DATA_DIR = _expanded_path(os.getenv("MYPRIVATEAI_DATA_DIR", "~/.myprivateai"))
MAX_UPLOAD_MB = int(os.getenv("MYPRIVATEAI_MAX_UPLOAD_MB", "50"))
LLM_PROVIDER = os.getenv("MYPRIVATEAI_LLM_PROVIDER", "ollama").strip().lower()
LLM_MODEL = os.getenv("MYPRIVATEAI_LLM_MODEL", "").strip()
LLM_BASE_URL = os.getenv("MYPRIVATEAI_LLM_BASE_URL", "http://127.0.0.1:11434").strip()
LLM_API_KEY = os.getenv("MYPRIVATEAI_LLM_API_KEY", "").strip()
SUPPORTED_LLM_PROVIDERS = {"ollama", "openai", "anthropic", "gemini", "openai_compatible"}
EMBEDDING_PROVIDER = os.getenv("MYPRIVATEAI_EMBEDDING_PROVIDER", "ollama").strip().lower()
EMBEDDING_MODEL = os.getenv("MYPRIVATEAI_EMBEDDING_MODEL", "").strip()
