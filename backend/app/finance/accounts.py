"""Assets and liabilities: accounts the household owns or owes, each with a history of dated balances."""

from datetime import date, datetime, timezone
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.database import DatabaseConnection, database, for_update
from app.core.errors import InvalidInputError, NotFoundError
from app.customers.sessions import CustomerSession, customer_for_upload

Side = Literal["asset", "liability"]
Kind = Literal["cash", "offset", "superannuation", "property", "investment", "vehicle",
               "mortgage", "credit_card", "car_loan", "personal_loan", "other"]
KINDS: dict[Side, set[str]] = {
    "asset": {"cash", "offset", "superannuation", "property", "investment", "vehicle", "other"},
    "liability": {"mortgage", "credit_card", "car_loan", "personal_loan", "other"},
}
AccountName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class BalanceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    as_of: date = Field(description="The date this balance or valuation applied.")
    amount_cents: int = Field(ge=0, le=100_000_000_000, description="Value owned or owed, never negative.")

    @model_validator(mode="after")
    def _check_date(self) -> "BalanceInput":
        if self.as_of.year < 2000 or self.as_of > date.today():
            raise ValueError("as_of must be between 2000 and today.")
        return self


class AccountChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: AccountName
    kind: Kind


class AccountInput(AccountChange):
    side: Side
    currency: str = Field(default="AUD", pattern=r"^[A-Z]{3}$")
    balance: BalanceInput = Field(description="The opening balance.")

    @model_validator(mode="after")
    def _check_kind(self) -> "AccountInput":
        check_kind(self.side, self.kind)
        return self


class Account(BaseModel):
    id: str
    name: str
    side: Side
    kind: Kind
    currency: str
    balance_cents: int = Field(description="The most recent balance.")
    as_of: date = Field(description="The date of the most recent balance.")
    history: list[BalanceInput] = Field(description="Every recorded balance, oldest first.")


def check_kind(side: str, kind: str) -> None:
    if kind not in KINDS[side]:
        raise ValueError(f"{kind} is not a kind of {side}.")


def _history(connection: DatabaseConnection, customer_id: str) -> dict[str, list[BalanceInput]]:
    rows = connection.execute(
        """SELECT b.account_id, b.as_of, b.amount_cents FROM account_balances b
           JOIN net_worth_accounts a ON a.id = b.account_id
           WHERE a.customer_id = :owner ORDER BY b.as_of""", {"owner": customer_id},
    ).fetchall()
    history: dict[str, list[BalanceInput]] = {}
    for row in rows:
        history.setdefault(row["account_id"], []).append(
            BalanceInput.model_construct(as_of=date.fromisoformat(row["as_of"]), amount_cents=row["amount_cents"]))
    return history


def _view(row, history: list[BalanceInput]) -> Account:
    latest = history[-1]
    return Account(id=row["id"], name=row["name"], side=row["side"], kind=row["kind"], currency=row["currency"],
                   balance_cents=latest.amount_cents, as_of=latest.as_of, history=history)


def list_accounts(customer_id: str, connection: DatabaseConnection | None = None) -> list[Account]:
    if connection is None:
        with database() as connection:
            return list_accounts(customer_id, connection)
    rows = connection.execute(
        "SELECT id, name, side, kind, currency FROM net_worth_accounts WHERE customer_id = :owner ORDER BY side, name",
        {"owner": customer_id},
    ).fetchall()
    history = _history(connection, customer_id)
    return [_view(row, history[row["id"]]) for row in rows if row["id"] in history]


def owned_account(connection: DatabaseConnection, customer_id: str, account_id: str):
    """Lock and return the account row, or raise 404 when another customer owns it or it does not exist."""
    query = for_update(connection, "SELECT id, side FROM net_worth_accounts WHERE id = :id AND customer_id = :owner")
    row = connection.execute(query, {"id": account_id, "owner": customer_id}).fetchone()
    if row is None:
        raise NotFoundError("Account not found.")
    return row


def find_account(connection: DatabaseConnection, customer_id: str, account_id: str) -> Account:
    return next(account for account in list_accounts(customer_id, connection) if account.id == account_id)


def create_account(session: CustomerSession, account: AccountInput) -> Account:
    with database(write=True) as connection:
        customer_id = customer_for_upload(connection, session)
        account_id, now = uuid4().hex, datetime.now(timezone.utc).isoformat()
        connection.execute(
            """INSERT INTO net_worth_accounts (id, customer_id, name, side, kind, currency, created_at)
               VALUES (:id, :owner, :name, :side, :kind, :currency, :now)""",
            {"id": account_id, "owner": customer_id, "now": now, "name": account.name, "side": account.side,
             "kind": account.kind, "currency": account.currency},
        )
        connection.execute(
            "INSERT INTO account_balances (account_id, as_of, amount_cents, created_at) VALUES (:id, :as_of, :amount, :now)",
            {"id": account_id, "as_of": account.balance.as_of.isoformat(), "amount": account.balance.amount_cents, "now": now},
        )
        return find_account(connection, customer_id, account_id)


def update_account(customer_id: str, account_id: str, change: AccountChange) -> Account:
    with database(write=True) as connection:
        row = owned_account(connection, customer_id, account_id)
        try:
            check_kind(row["side"], change.kind)
        except ValueError as error:
            raise InvalidInputError(str(error)) from None
        connection.execute("UPDATE net_worth_accounts SET name = :name, kind = :kind WHERE id = :id",
                           {"id": account_id, "name": change.name, "kind": change.kind})
        return find_account(connection, customer_id, account_id)


def delete_account(customer_id: str, account_id: str) -> None:
    with database(write=True) as connection:
        owned_account(connection, customer_id, account_id)
        connection.execute("DELETE FROM account_balances WHERE account_id = :id", {"id": account_id})
        connection.execute("DELETE FROM net_worth_accounts WHERE id = :id", {"id": account_id})
