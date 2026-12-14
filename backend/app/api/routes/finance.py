from fastapi import APIRouter, Response

from app.billing.category_settings import read_settings
from app.billing.store import list_statements
from app.customers.dependencies import Customer, OptionalCustomer, UploadSession
from app.finance.expenses import (
    ManualExpense,
    ManualExpenseInput,
    create_expense,
    delete_expense,
    list_expenses,
    update_expense,
)
from app.finance.monthly_summary import MonthlySummary, summarize_months

router = APIRouter(prefix="/finance", tags=["finance"])


@router.get("/monthly-summary", response_model=MonthlySummary)
def get_monthly_summary(
    customer: OptionalCustomer, start: str | None = None, end: str | None = None,
) -> MonthlySummary:
    """Spending per calendar month from credit cards and manual expenses; start and end are inclusive YYYY-MM."""
    if not customer:
        return summarize_months([], start, end)
    return summarize_months(
        list_statements(customer), start, end, expenses=list_expenses(customer),
        valid_categories=read_settings(customer).categories,
    )


@router.get("/expenses", response_model=list[ManualExpense])
def get_expenses(customer: OptionalCustomer) -> list[ManualExpense]:
    return list_expenses(customer) if customer else []


@router.post("/expenses", response_model=ManualExpense, status_code=201)
def add_expense(expense: ManualExpenseInput, session: UploadSession) -> ManualExpense:
    return create_expense(session, expense)


@router.put("/expenses/{expense_id}", response_model=ManualExpense)
def change_expense(expense_id: str, expense: ManualExpenseInput, customer: Customer) -> ManualExpense:
    return update_expense(customer, expense_id, expense)


@router.delete("/expenses/{expense_id}", status_code=204)
def remove_expense(expense_id: str, customer: Customer) -> Response:
    delete_expense(customer, expense_id)
    return Response(status_code=204)
