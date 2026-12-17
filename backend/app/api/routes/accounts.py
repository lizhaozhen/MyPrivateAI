from datetime import date

from fastapi import APIRouter, Response

from app.customers.dependencies import Customer, OptionalCustomer, UploadSession
from app.finance.accounts import (
    Account,
    AccountChange,
    AccountInput,
    BalanceInput,
    create_account,
    delete_account,
    list_accounts,
    update_account,
)
from app.finance.balances import delete_balance, record_balance
from app.finance.home_loan import HomeLoanSimulation, simulate_home_loan
from app.finance.loan_simulation import LoanTerms
from app.finance.net_worth import NetWorth, summarize_net_worth

router = APIRouter(prefix="/finance", tags=["assets and liabilities"])


@router.get("/accounts", response_model=list[Account])
def get_accounts(customer: OptionalCustomer) -> list[Account]:
    return list_accounts(customer) if customer else []


@router.get("/net-worth", response_model=NetWorth)
def get_net_worth(customer: OptionalCustomer) -> NetWorth:
    """Current totals plus month-end net worth since the first recorded balance."""
    return summarize_net_worth(list_accounts(customer) if customer else [])


@router.post("/accounts", response_model=Account, status_code=201)
def add_account(account: AccountInput, session: UploadSession) -> Account:
    return create_account(session, account)


@router.put("/accounts/{account_id}", response_model=Account)
def change_account(account_id: str, change: AccountChange, customer: Customer) -> Account:
    return update_account(customer, account_id, change)


@router.delete("/accounts/{account_id}", status_code=204)
def remove_account(account_id: str, customer: Customer) -> Response:
    delete_account(customer, account_id)
    return Response(status_code=204)


@router.post("/accounts/{account_id}/balances", response_model=Account)
def add_balance(account_id: str, balance: BalanceInput, customer: Customer) -> Account:
    """Record a balance; a balance already recorded for the same date is replaced."""
    return record_balance(customer, account_id, balance)


@router.delete("/accounts/{account_id}/balances/{as_of}", response_model=Account)
def remove_balance(account_id: str, as_of: date, customer: Customer) -> Account:
    return delete_balance(customer, account_id, as_of)


@router.post("/home-loan/simulation", response_model=HomeLoanSimulation)
def run_home_loan_simulation(terms: LoanTerms, customer: OptionalCustomer) -> HomeLoanSimulation:
    """Project the mortgage and offset month by month; changes nothing."""
    return simulate_home_loan(customer, terms)
