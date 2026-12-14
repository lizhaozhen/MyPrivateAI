from fastapi import APIRouter

from app.billing.category_settings import CategoryChanges, CategorySettings, read_settings, update_settings
from app.billing.monthly_summary import MonthlySummary, summarize_months
from app.billing.schemas import SavedStatement, TransactionCategoryUpdate
from app.billing.store import list_statements, update_category
from app.customers.dependencies import Customer, OptionalCustomer

router = APIRouter(prefix="/bills", tags=["bills"])


@router.get("/statements", response_model=list[SavedStatement])
def get_statements(customer: OptionalCustomer) -> list[SavedStatement]:
    return list_statements(customer) if customer else []


@router.get("/monthly-summary", response_model=MonthlySummary)
def get_monthly_summary(
    customer: OptionalCustomer, start: str | None = None, end: str | None = None,
) -> MonthlySummary:
    """Spending per calendar month across saved statements; start and end are inclusive YYYY-MM."""
    return summarize_months(list_statements(customer) if customer else [], start, end)


@router.patch("/statements/{document_id}/transactions/{index}/category", response_model=SavedStatement)
def set_transaction_category(
    document_id: str, index: int, update: TransactionCategoryUpdate, customer: Customer,
) -> SavedStatement:
    return update_category(customer, document_id, index, update)


@router.get("/categories", response_model=CategorySettings)
def get_categories(customer: OptionalCustomer) -> CategorySettings:
    return read_settings(customer) if customer else CategorySettings()


@router.put("/categories", response_model=CategorySettings)
def apply_category_changes(changes: CategoryChanges, customer: Customer) -> CategorySettings:
    return update_settings(customer, changes)
