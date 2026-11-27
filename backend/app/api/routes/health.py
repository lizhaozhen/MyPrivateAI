from fastapi import APIRouter

from app.core.config import LLM_API_KEY, LLM_MODEL, LLM_PROVIDER, SUPPORTED_LLM_PROVIDERS

router = APIRouter()


@router.get("/health")
def health() -> dict:
    """Report app readiness without exposing user data or contacting Ollama."""
    return {
        "status": "ok",
        "model_provider": LLM_PROVIDER,
        "model_scope": "local" if LLM_PROVIDER == "ollama" else "hosted",
        "model_configuration_complete": bool(
            LLM_PROVIDER in SUPPORTED_LLM_PROVIDERS
            and LLM_MODEL
            and (LLM_PROVIDER == "ollama" or LLM_API_KEY)
        ),
    }
