# Finance: monthly spending and manual expenses

[简体中文](FINANCE.zh-CN.md)

The **Finance** page combines two sources of spending:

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
- `spending_cents`: the sum of both, plus the same total by category ID in `categories`;
- `fees_cents`: card fees and interest;
- `payments_cents`: card repayments as a positive amount. Repayments are not spending;
- `transaction_count`: card transactions plus manual payments.

A card transaction with the same date, description, amount and type in two different statements, for example from overlapping statements or the same PDF uploaded twice, is counted once and reported in `duplicate_transactions`. Repeats within one statement are kept. Undated card transactions are left out and counted in `undated_transactions`.

The page shows the latest month, the monthly average and the fees as cards. A stacked bar chart shows card and manual spending per month; choosing a bar or a month button shows that month's categories as a ring chart with shares and amounts, plus the card and manual totals. Charts use [Recharts](https://recharts.org/) in [SpendingCharts.tsx](../../frontend/src/features/finance/SpendingCharts.tsx). The endpoints return plain JSON so later AI questions can call them as tools. [Monthly summary tests](../../backend/tests/test_monthly_summary.py)
