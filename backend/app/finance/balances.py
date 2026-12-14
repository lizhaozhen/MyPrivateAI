"""Record and remove the dated balances of an asset or liability account."""

from datetime import date, datetime, timezone

from app.core.database import database
from app.core.errors import ConflictError, NotFoundError
from app.finance.accounts import Account, BalanceInput, find_account, owned_account


def record_balance(customer_id: str, account_id: str, balance: BalanceInput) -> Account:
    """Add a balance, replacing any balance already recorded for the same date."""
    with database(write=True) as connection:
        owned_account(connection, customer_id, account_id)
        values = {"id": account_id, "as_of": balance.as_of.isoformat(), "amount": balance.amount_cents,
                  "now": datetime.now(timezone.utc).isoformat()}
        connection.execute("DELETE FROM account_balances WHERE account_id = :id AND as_of = :as_of", values)
        connection.execute(
            "INSERT INTO account_balances (account_id, as_of, amount_cents, created_at) VALUES (:id, :as_of, :amount, :now)",
            values,
        )
        return find_account(connection, customer_id, account_id)


def delete_balance(customer_id: str, account_id: str, as_of: date) -> Account:
    """Remove one recorded balance; an account always keeps at least one."""
    with database(write=True) as connection:
        owned_account(connection, customer_id, account_id)
        dates = [row["as_of"] for row in connection.execute(
            "SELECT as_of FROM account_balances WHERE account_id = :id", {"id": account_id}).fetchall()]
        if as_of.isoformat() not in dates:
            raise NotFoundError("Balance not found.")
        if len(dates) == 1:
            raise ConflictError("An account needs at least one balance. Delete the account instead.")
        connection.execute("DELETE FROM account_balances WHERE account_id = :id AND as_of = :as_of",
                           {"id": account_id, "as_of": as_of.isoformat()})
        return find_account(connection, customer_id, account_id)
