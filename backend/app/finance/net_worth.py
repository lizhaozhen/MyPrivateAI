"""Total assets, liabilities and net worth now and at the end of each month since the first balance."""

from calendar import monthrange
from datetime import date

from pydantic import BaseModel, Field

from app.finance.accounts import Account


class NetWorthPoint(BaseModel):
    month: str = Field(description="Calendar month as YYYY-MM; values are as at its last day, or today.")
    assets_cents: int
    liabilities_cents: int
    net_worth_cents: int


class NetWorth(BaseModel):
    currency: str = "AUD"
    assets_cents: int = 0
    liabilities_cents: int = 0
    net_worth_cents: int = 0
    months: list[NetWorthPoint] = Field(default_factory=list, description="Oldest month first.")


def _balance_on(account: Account, day: date) -> int:
    """The latest balance recorded on or before the day, or zero before the first one."""
    amount = 0
    for point in account.history:
        if point.as_of > day:
            break
        amount = point.amount_cents
    return amount


def _point(accounts: list[Account], month: str, day: date) -> NetWorthPoint:
    totals = {"asset": 0, "liability": 0}
    for account in accounts:
        totals[account.side] += _balance_on(account, day)
    return NetWorthPoint(month=month, assets_cents=totals["asset"], liabilities_cents=totals["liability"],
                         net_worth_cents=totals["asset"] - totals["liability"])


def _month_ends(first: date, today: date) -> list[tuple[str, date]]:
    year, month, ends = first.year, first.month, []
    while (year, month) <= (today.year, today.month):
        end = date(year, month, monthrange(year, month)[1])
        ends.append((f"{year:04d}-{month:02d}", min(end, today)))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return ends


def summarize_net_worth(accounts: list[Account], today: date | None = None) -> NetWorth:
    today = today or date.today()
    if not accounts:
        return NetWorth()
    first = min(account.history[0].as_of for account in accounts)
    months = [_point(accounts, month, day) for month, day in _month_ends(first, today)]
    now = months[-1]
    return NetWorth(assets_cents=now.assets_cents, liabilities_cents=now.liabilities_cents,
                    net_worth_cents=now.net_worth_cents, months=months)
