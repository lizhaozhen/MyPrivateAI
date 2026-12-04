from fastapi import APIRouter

from app.billing.category_settings import CategoryChanges, CategorySettings, read_settings, update_settings
from app.billing.schemas import SavedStatement, TransactionCategoryUpdate
from app.billing.store import list_statements, update_category

router = APIRouter(prefix="/bills", tags=["bills"])


@router.get("/statements", response_model=list[SavedStatement])
def get_statements() -> list[SavedStatement]:
    return list_statements()


@router.patch("/statements/{document_id}/transactions/{index}/category", response_model=SavedStatement)
def set_transaction_category(
    document_id: str, index: int, update: TransactionCategoryUpdate,
) -> SavedStatement:
    return update_category(document_id, index, update)


@router.get("/categories", response_model=CategorySettings)
def get_categories() -> CategorySettings:
    return read_settings()


@router.put("/categories", response_model=CategorySettings)
def apply_category_changes(changes: CategoryChanges) -> CategorySettings:
    return update_settings(changes)
