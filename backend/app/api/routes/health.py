from fastapi import APIRouter

from app.core.config import LLM_API_KEY, LLM_MODEL, LLM_PROVIDER, SUPPORTED_LLM_PROVIDERS

router = APIRouter()


@router.get("/health")
def health() -> dict:
    """Report configuration readiness without exposing user data."""
    return {
        "status": "ok",
        "model_provider": LLM_PROVIDER,
        "model_scope": "hosted",
        "model_configuration_complete": bool(
            LLM_PROVIDER in SUPPORTED_LLM_PROVIDERS
            and LLM_MODEL
            and bool(LLM_API_KEY)
        ),
    }
