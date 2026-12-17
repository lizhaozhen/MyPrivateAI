# Overview and Spending

[简体中文](FINANCE.zh-CN.md)

## Pages

The sidebar groups the money pages by the question they answer:

| Page | Path | What it shows |
| --- | --- | --- |
| Overview | `/` | An introduction to the app, the getting-started steps and a card linking to each feature. It shows no figures. [Overview.tsx](../../frontend/src/features/overview/Overview.tsx) |
| Spending → Summary | `/spending` | Monthly spending with filters, described below. |
| Spending → Credit cards | `/spending/credit-cards` | Saved statements and their transactions. [Details](CREDIT_CARDS.md) |
| Spending → Manual expenses | `/spending/manual` | Manual expenses, described below. |
| Spending → Categories | `/spending/categories` | The category list and description rules, shared by both sources. [Details](CREDIT_CARDS.md) |
| Home loan | `/home-loan` | Mortgage and offset accounts. [Details](ASSETS.md#home-loan) |
| Net worth | `/net-worth` | All accounts and net worth. [Details](ASSETS.md) |

Old addresses (`/finance`, `/credit-cards`, `/credit-cards/categories`, `/bills`, `/assets`) redirect to the new ones.

Spending combines two sources:

- **Credit cards**: transactions from saved statements, with your current category rules applied. [PDF and Credit Cards implementation](CREDIT_CARDS.md)
- **Manual expenses**: anything that is not on a credit card, such as cash, bank transfers, direct debits and BPAY bills.

## Manual expenses

Each manual expense has a name, an amount, a category from the same catalogue as credit cards, a frequency and a date. The frequencies are one time only, weekly, every two weeks, monthly, quarterly, twice a year and yearly. For a one-off expense the date is the day it was paid. For a repeating expense it is the first payment, and an optional end date stops the schedule. Amounts are stored in AUD.

Monthly, quarterly, twice-yearly and yearly payments keep the day of the month of the first payment. When a month is shorter, the payment falls on its last day, so a monthly payment from 31 January falls on 28 February and 31 March. Weekly and fortnightly payments step 7 or 14 days. [Schedule implementation](../../backend/app/finance/schedule.py) · [Tests](../../backend/tests/test_schedule.py)

The list shows each expense's next due date and, for repeating expenses, its monthly equivalent: the amount times the payments per year, divided by 12. A fortnightly $500 is about $1,083 a month, not $1,000. The heading adds these up as the regular monthly cost.

| Method and path | Purpose |
| --- | --- |
| `GET /api/finance/expenses` | List the customer's manual expenses with `monthly_equivalent_cents` and `next_date` |
| `POST /api/finance/expenses` | Add an expense. The first one starts a guest session, as the first PDF upload does |
| `PUT /api/finance/expenses/{id}` | Replace an expense |
| `DELETE /api/finance/expenses/{id}` | Delete an expense |

Expenses are stored in the `manual_expenses` table, added by schema migration 2. [Implementation](../../backend/app/finance/expenses.py) · [Tests](../../backend/tests/test_manual_expenses.py)

## Monthly spending

`GET /api/finance/monthly-summary?start=YYYY-MM&end=YYYY-MM` returns one entry per calendar month and currency. Both bounds are optional and inclusive. [Implementation](../../backend/app/finance/monthly_summary.py)

- Credit card transactions count in the month of their transaction date, not the statement period, so a statement that spans two months contributes to both.
- A manual expense counts once on each due date from its first payment up to today. Future payments are not counted as spending yet. A manual expense whose category was deleted counts as Others.

Each month returns:

- `card_spending_cents`: card purchases minus refunds;
- `manual_spending_cents`: manual expenses due that month;
- `spending_cents`: the sum of both, plus the same total by category ID in `categories`, split into `card_categories` and `manual_categories`;
- `fees_cents`: card fees and interest;
- `payments_cents`: card repayments as a positive amount. Repayments are not spending;
- `transaction_count`: card transactions plus manual payments.

A card transaction with the same date, description, amount and type in two different statements, for example from overlapping statements or the same PDF uploaded twice, is counted once and reported in `duplicate_transactions`. Repeats within one statement are kept. Undated card transactions are left out and counted in `undated_transactions`.

Filters at the top of the Summary narrow the page to the latest 3, 6 or 12 months (or all), to one source (credit cards or manual expenses) and to one category. They work in the browser on the per-source category totals; **Clear filters** resets them. With a source or category filter, a month's total counts only matching spending, and fees still cover all card fees in the months shown. [spendingFilter.ts](../../frontend/src/features/finance/spendingFilter.ts)

The page shows the latest month, the monthly average and the fees as cards. A stacked bar chart shows card and manual spending per month; choosing a bar or a month button shows that month's categories as a ring chart with shares and amounts, plus the card and manual totals. Charts use [Recharts](https://recharts.org/) in [SpendingCharts.tsx](../../frontend/src/features/finance/SpendingCharts.tsx). The endpoints return plain JSON so later AI questions can call them as tools. [Monthly summary tests](../../backend/tests/test_monthly_summary.py)
