"""Small environment-based settings module; never stores user content."""

import os
from pathlib import Path

from dotenv import load_dotenv


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(REPOSITORY_ROOT / ".env")


def _expanded_path(value: str) -> Path:
    return Path(value).expanduser().resolve()


DATA_DIR = _expanded_path(os.getenv("MYPRIVATEAI_DATA_DIR", "~/.myprivateai"))
DATABASE_PATH = DATA_DIR / "myprivateai.sqlite3"
MAX_UPLOAD_MB = int(os.getenv("MYPRIVATEAI_MAX_UPLOAD_MB", "50"))
LLM_PROVIDER = os.getenv("MYPRIVATEAI_LLM_PROVIDER", "openai").strip().lower()
LLM_MODEL = os.getenv("MYPRIVATEAI_LLM_MODEL", "gpt-6-luna").strip()
LLM_BASE_URL = os.getenv(
    "MYPRIVATEAI_LLM_BASE_URL", "https://api.openai.com/v1"
).strip()
LLM_API_KEY = os.getenv("MYPRIVATEAI_LLM_API_KEY", "").strip()
SUPPORTED_LLM_PROVIDERS = {"openai", "ollama"}
EMBEDDING_PROVIDER = os.getenv("MYPRIVATEAI_EMBEDDING_PROVIDER", "openai").strip().lower()
EMBEDDING_MODEL = os.getenv("MYPRIVATEAI_EMBEDDING_MODEL", "text-embedding-3-small").strip()
EMBEDDING_BASE_URL = os.getenv("MYPRIVATEAI_EMBEDDING_BASE_URL", LLM_BASE_URL).strip()
SUPPORTED_EMBEDDING_PROVIDERS = {"openai", "ollama"}
VECTOR_DIR = DATA_DIR / "vectors"

DATABASE_URL = os.getenv("MYPRIVATEAI_DATABASE_URL", "").strip()
PDF_STORAGE = os.getenv("MYPRIVATEAI_PDF_STORAGE", "local").strip().lower()
BLOB_ACCOUNT_URL = os.getenv("MYPRIVATEAI_BLOB_ACCOUNT_URL", "").strip()
BLOB_CONTAINER = os.getenv("MYPRIVATEAI_BLOB_CONTAINER", "documents").strip()
