from fastapi import APIRouter

from app.core.config import (
    EMBEDDING_PROVIDER, LLM_API_KEY, LLM_MODEL, LLM_PROVIDER,
    SUPPORTED_LLM_PROVIDERS,
)

router = APIRouter()


@router.get("/health")
def health() -> dict:
    """Report configuration readiness without exposing user data."""
    return {
        "status": "ok",
        "model_provider": LLM_PROVIDER,
        "model_scope": "local" if LLM_PROVIDER == "ollama" else "hosted",
        "embedding_provider": EMBEDDING_PROVIDER,
        "embedding_scope": "local" if EMBEDDING_PROVIDER == "ollama" else "hosted",
        "model_configuration_complete": bool(
            LLM_PROVIDER in SUPPORTED_LLM_PROVIDERS
            and LLM_MODEL
            and (LLM_PROVIDER == "ollama" or bool(LLM_API_KEY))
        ),
    }
