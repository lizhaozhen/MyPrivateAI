# Net worth and home loan

[简体中文](ASSETS.zh-CN.md)

The **Net worth** page at `/net-worth` records what the household owns and owes and shows net worth over time. Every balance is entered by hand for now. Credit card debt is also entered by hand. It is not yet taken from uploaded statements.

## Accounts and balances

Each account has a name, a side (asset or liability) and a type. The side is fixed when the account is created. The type can change later, within the same side.

| Side | Types |
| --- | --- |
| Asset | Cash & savings, offset account, superannuation, property, investments, vehicle, other |
| Liability | Mortgage, credit card, car loan, personal loan, other |

An account starts with an opening balance and its date. **Update** records a new balance. Every balance is kept as a dated entry, so the account builds a history. Recording a second balance for the same date replaces the first. **History** lists the entries newest first, and a mistaken entry can be deleted. An account always keeps at least one balance. To remove its last balance, delete the account.

Amounts are positive: an asset's value or the amount still owed on a liability. Zero is allowed, for example for a paid-off loan. Dates run from 2000 to today. All amounts are in AUD. [Implementation](../../backend/app/finance/accounts.py) · [Balances](../../backend/app/finance/balances.py)

## Net worth

Net worth is the sum of each asset's latest balance minus the sum of each liability's latest balance. The trend chart shows assets, liabilities and net worth at the end of each month, from the month of the earliest balance to the current month. At each month end, every account counts at its latest balance on or before that day. Before its first balance an account counts as zero. The current month is valued as of today. The chart appears once there are at least two months. [Implementation](../../backend/app/finance/net_worth.py) · [Tests](../../backend/tests/test_net_worth.py)

## API

| Method and path | Purpose |
| --- | --- |
| `GET /api/finance/accounts` | List accounts with their latest balance and full history |
| `POST /api/finance/accounts` | Add an account with its opening balance. The first one starts a guest session, as the first manual expense does |
| `PUT /api/finance/accounts/{id}` | Rename an account or change its type |
| `DELETE /api/finance/accounts/{id}` | Delete an account and all its balances |
| `POST /api/finance/accounts/{id}/balances` | Record a balance, replacing one for the same date |
| `DELETE /api/finance/accounts/{id}/balances/{YYYY-MM-DD}` | Delete one balance. Returns 409 when it is the last one |
| `GET /api/finance/net-worth` | Current totals and month-end values |

Schema migration 4 adds the `net_worth_accounts` and `account_balances` tables.

## Home loan

The **Home loan** page at `/home-loan` reads the same accounts. It adds up every liability of type Mortgage and every asset of type Offset account, and shows the loan balance, the offset and what is owed after the offset (never below zero). A chart shows the three over time once there are balances on two dates: at each date every account counts at its latest balance on or before that date, and as zero before its first. The page lists the accounts with their last update. Balances are still recorded on the Net worth page. [homeLoan.ts](../../frontend/src/features/homeLoan/homeLoan.ts) · [Tests](../../frontend/src/features/homeLoan/homeLoan.test.ts)

## Not yet

- Reading credit card debt from uploaded statements.
- Assistant tools, such as answering "what is my net worth?" or recording a balance from chat.
- Interest rate, repayments and a payoff date for the home loan, which come with the home loan simulation.
