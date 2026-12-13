from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import (
    EMBEDDING_PROVIDER,
    LLM_API_KEY,
    LLM_MODEL,
    LLM_PROVIDER,
    SUPPORTED_LLM_PROVIDERS,
)
from app.core.database import DatabaseError, database
from app.documents.service import get_pdf_storage
from app.documents.storage import PdfStorage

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


@router.get("/ready")
def ready(storage: Annotated[PdfStorage, Depends(get_pdf_storage)]) -> dict[str, str]:
    try:
        with database() as connection:
            connection.execute("SELECT 1")
        storage.check()
    except (OSError, DatabaseError) as error:
        raise HTTPException(status_code=503, detail="Configured persistence is unavailable.") from error
    return {"status": "ready"}
