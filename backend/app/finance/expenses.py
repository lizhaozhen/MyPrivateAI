"""Manual expenses: amounts paid outside credit cards, once or on a repeating schedule."""

from datetime import date, datetime, timezone
from typing import Annotated
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.billing.category_settings import CategoryId, read_settings
from app.core.database import DatabaseConnection, database, for_update
from app.core.errors import InvalidInputError, NotFoundError
from app.customers.sessions import CustomerSession, customer_for_upload
from app.finance.schedule import Frequency, monthly_equivalent_cents, next_occurrence

ExpenseName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
COLUMNS = "id, name, amount_cents, currency, category, frequency, start_date, end_date"


class ManualExpenseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ExpenseName
    amount_cents: int = Field(gt=0, le=10_000_000_000)
    currency: str = Field(default="AUD", pattern=r"^[A-Z]{3}$")
    category: CategoryId
    frequency: Frequency
    start_date: date = Field(description="The date it was or will be paid; the first payment when it repeats.")
    end_date: date | None = Field(default=None, description="The last date a repeating expense can fall due.")

    @model_validator(mode="after")
    def _check_dates(self) -> "ManualExpenseInput":
        if self.start_date.year < 2000:
            raise ValueError("start_date must be in 2000 or later.")
        if self.end_date is not None and (self.frequency == "once" or self.end_date < self.start_date):
            raise ValueError("end_date must follow start_date and only applies to repeating expenses.")
        return self


class ManualExpense(ManualExpenseInput):
    id: str
    monthly_equivalent_cents: int
    next_date: date | None


def _view(row) -> ManualExpense:
    values = dict(row)
    expense = ManualExpenseInput.model_validate({key: values[key] for key in ManualExpenseInput.model_fields})
    return ManualExpense(
        **expense.model_dump(), id=values["id"],
        monthly_equivalent_cents=monthly_equivalent_cents(expense.frequency, expense.amount_cents),
        next_date=next_occurrence(expense.frequency, expense.start_date, expense.end_date, date.today()),
    )


def _check_category(connection: DatabaseConnection, customer_id: str, category: str) -> None:
    if category not in read_settings(customer_id, connection).categories:
        raise InvalidInputError("Choose a valid category.")


def list_expenses(customer_id: str) -> list[ManualExpense]:
    with database() as connection:
        rows = connection.execute(
            f"SELECT {COLUMNS} FROM manual_expenses WHERE customer_id = :owner ORDER BY start_date DESC, name",
            {"owner": customer_id},
        ).fetchall()
    return [_view(row) for row in rows]


def create_expense(session: CustomerSession, expense: ManualExpenseInput) -> ManualExpense:
    with database(write=True) as connection:
        customer_id = customer_for_upload(connection, session)
        _check_category(connection, customer_id, expense.category)
        values = {**expense.model_dump(mode="json"), "id": uuid4().hex, "owner": customer_id,
                  "created_at": datetime.now(timezone.utc).isoformat()}
        connection.execute(
            f"""INSERT INTO manual_expenses ({COLUMNS}, customer_id, created_at) VALUES (
                :id, :name, :amount_cents, :currency, :category, :frequency, :start_date, :end_date,
                :owner, :created_at)""", values,
        )
    return _view(values)


def update_expense(customer_id: str, expense_id: str, expense: ManualExpenseInput) -> ManualExpense:
    with database(write=True) as connection:
        query = for_update(connection, "SELECT id FROM manual_expenses WHERE id = :id AND customer_id = :owner")
        if connection.execute(query, {"id": expense_id, "owner": customer_id}).fetchone() is None:
            raise NotFoundError("Expense not found.")
        _check_category(connection, customer_id, expense.category)
        values = {**expense.model_dump(mode="json"), "id": expense_id}
        connection.execute(
            """UPDATE manual_expenses SET name = :name, amount_cents = :amount_cents, currency = :currency,
               category = :category, frequency = :frequency, start_date = :start_date, end_date = :end_date
               WHERE id = :id""", values,
        )
    return _view(values)


def delete_expense(customer_id: str, expense_id: str) -> None:
    with database(write=True) as connection:
        deleted = connection.execute(
            "DELETE FROM manual_expenses WHERE id = :id AND customer_id = :owner",
            {"id": expense_id, "owner": customer_id},
        )
        if deleted.rowcount == 0:
            raise NotFoundError("Expense not found.")
