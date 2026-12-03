from fastapi import APIRouter

from app.billing.schemas import SavedStatement
from app.billing.store import list_statements

router = APIRouter(prefix="/bills", tags=["bills"])


@router.get("/statements", response_model=list[SavedStatement])
def get_statements() -> list[SavedStatement]:
    return list_statements()
