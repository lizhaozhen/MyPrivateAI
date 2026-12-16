"""Assistant tools for spending: record a manual expense, list them, and read monthly totals."""

import datetime as dt
import json
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.assistant import actions
from app.assistant.tools import AssistantContext, NoArguments, Tool
from app.billing.store import list_statements
from app.core.errors import InvalidInputError
from app.customers.sessions import CustomerSession
from app.finance.expenses import ManualExpenseInput, create_expense, list_expenses
from app.finance.monthly_summary import MONTH_PATTERN, summarize_months
from app.finance.schedule import Frequency

Month = Annotated[str | None, Field(default=None, pattern=MONTH_PATTERN, description="Calendar month as YYYY-MM.")]


class ExpenseArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)] = Field(
        description="Short name for the expense, such as Haircut or Car insurance.")
    amount: float = Field(gt=0, le=100_000_000, description="Amount in dollars for one payment, such as 35 or 89.95.")
    category: str = Field(description="Category ID for the expense.")
    frequency: Frequency = Field(default="once", description="once for a single payment, otherwise how often it repeats.")
    date: dt.date = Field(description="Payment date as YYYY-MM-DD; for a repeating expense, the first payment date.")
    end_date: dt.date | None = Field(default=None, description="Last date a repeating expense can fall due, if any.")


class SummaryArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: Month = None
    end: Month = None


def _dollars(cents: int) -> float:
    return round(cents / 100, 2)


def propose_expense(context: AssistantContext, arguments: ExpenseArguments) -> str:
    if arguments.category not in context.categories:
        raise InvalidInputError(f"Unknown category {arguments.category}. Choose one of: {', '.join(context.categories)}.")
    expense = ManualExpenseInput(
        name=arguments.name, amount_cents=round(arguments.amount * 100), category=arguments.category,
        frequency=arguments.frequency, start_date=arguments.date, end_date=arguments.end_date,
    )
    context.actions.append(actions.propose(context.session, "add_manual_expense", expense.model_dump(mode="json")))
    return ("The expense is shown to the user on a card to confirm or cancel. It is not saved yet. "
            "Tell the user to check the card and confirm it.")


def save_expense(session: CustomerSession, arguments: dict[str, Any]) -> dict[str, Any]:
    return create_expense(session, ManualExpenseInput.model_validate(arguments)).model_dump(mode="json")


def describe_expenses(context: AssistantContext, _: NoArguments) -> str:
    expenses = list_expenses(context.customer_id) if context.customer_id else []
    return json.dumps([{
        "name": item.name, "amount": _dollars(item.amount_cents), "currency": item.currency,
        "category": context.categories.get(item.category, item.category), "frequency": item.frequency,
        "date": str(item.start_date), "end_date": str(item.end_date) if item.end_date else None,
        "next_date": str(item.next_date) if item.next_date else None,
        "monthly_equivalent": _dollars(item.monthly_equivalent_cents),
    } for item in expenses])


def describe_months(context: AssistantContext, arguments: SummaryArguments) -> str:
    customer = context.customer_id
    statements, expenses = (list_statements(customer), list_expenses(customer)) if customer else ([], [])
    categories = context.categories
    summary = summarize_months(statements, arguments.start, arguments.end, expenses=expenses, valid_categories=categories)
    return json.dumps({"months": [{
        "month": month.month, "currency": month.currency, "total": _dollars(month.spending_cents),
        "credit_card": _dollars(month.card_spending_cents), "manual": _dollars(month.manual_spending_cents),
        "fees_and_interest": _dollars(month.fees_cents), "payments": month.transaction_count,
        "by_category": {categories.get(key, key): _dollars(cents) for key, cents in month.categories.items()},
    } for month in summary.months], "undated_card_transactions": summary.undated_transactions})


FINANCE_TOOLS = [
    Tool("add_manual_expense",
         "Propose recording spending that is not on a credit card, such as cash, transfers or bills. "
         "The user must confirm it before it is saved. Ask first if the amount or date is unclear.",
         ExpenseArguments, "write", propose_expense, save_expense),
    Tool("list_manual_expenses",
         "List the spending the user recorded in the app, such as insurance, bills, subscriptions and lessons, "
         "with amounts, how often they repeat and the next due date. Use it before searching documents when "
         "the question is about one of these payments, such as when the car insurance is due next.",
         NoArguments, "read", describe_expenses),
    Tool("get_monthly_summary",
         "Spending per calendar month from credit card statements and manual expenses, with category totals. "
         "Months with no spending are left out. Optionally limit to a start and end month.",
         SummaryArguments, "read", describe_months),
]
