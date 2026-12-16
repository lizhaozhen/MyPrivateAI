# Family Finance Dashboard

> **Archived.** An earlier plan for a widget dashboard. Parts of it have since been built differently (Finance, Assets & Liabilities, SQLite storage). The current plan is in the [roadmap](../ROADMAP.md).

[简体中文](FAMILY_FINANCE_DASHBOARD.zh-CN.md)

Build a family finance dashboard in MyPrivateAI that people can try within a few weeks. The dashboard opens with fictional data for an Australian household. People can add, drag and resize widgets, change a few figures, or ask AI a question and add the result to the dashboard.

## Agreed approach

- Keep the existing React, TypeScript, Next.js, Tailwind and FastAPI stack. Add a Family Finance entry to the workspace.
- Use **React Grid Layout** for widget placement, sizing and responsive layouts. On desktop, users drag and resize widgets in Edit Layout mode. On phones, start with a single-column layout in dashboard order. The application defines card titles, colours, contents and configuration forms.
- Reuse **shadcn/ui** cards, dialogs and form components as needed, using `dashboard-01` as a reference for the page structure. Add **Recharts** when the first trend chart is ready. The open-source versions of all three tools use the MIT licence.
- For the first version, FastAPI reads and writes `finance/dashboard.json` in the existing local data directory. In Docker, the path is `/data/finance/dashboard.json`. Review the data produced during testing before deciding whether to migrate to SQLite. SQLite is a relational database with tables, foreign keys and transactions, and the database itself can live in a local file.
- Use fictional sample data for the public demo. Each visitor can make independent changes and reset the sample data. Implement session isolation before public deployment.

## Widgets and data

| Widget | What to show in the first version |
| --- | --- |
| Household profile | Household name, members and a short bio |
| Custom number | Title, monetary or numeric value, unit and reporting period. Start with manual entry and support imported data later. |
| Monthly cash flow | Take-home income, actual spending and monthly surplus |
| Bills and due dates | Amounts, upcoming due dates and payment status for bills such as electricity, water and internet. Record and display insurance and registration (rego) separately for two cars. |
| Assets and balances | Savings, offset, superannuation, property and other assets, plus loan balances. Show the date of each balance or valuation. |
| Mortgage offset | Use the loan principal, interest rate, repayment frequency, offset balance and expected monthly transfer to compare the current plan with a different allocation of the monthly surplus. |
| Superannuation | Record each member's current balance, expected annual contributions credited to the account, assumed net return and retirement year. Show their projected balance at retirement. |

Add a `schemaVersion` to the JSON file. Initially, keep the layout, widget settings and financial records in the same file. The layout links widget IDs to their positions and sizes (`x/y/w/h`). Each widget stores its type, title, reporting period and data reference. A single electricity bill record can appear in both a number card and a trend chart.

Keep actual payments, upcoming bills and projections as separate records. Allow the billing frequency and the widget's reporting period to be set independently. Moving money from an everyday account to the household's own offset is an internal transfer. The mortgage simulation shows when the offset balance would cover the remaining principal and when the principal would reach zero if scheduled repayments continue.

## Implementation order

Try each completed item with the sample household before starting the next one.

- [ ] **1. Editable dashboard.** Build the finance page, sample household and default widgets. Add a number card, drag and resize it, save the layout to JSON, and restore it after a refresh.
- [ ] **2. Manual entry and monthly overview.** Edit income, bills and account balances. Enter insurance and registration for each of two cars, then see the monthly surplus and upcoming due dates on one page.
- [ ] **3. Mortgage offset simulation.** Use the monthly surplus in the simulation. Compare the current plan with an additional monthly transfer to the offset and show a trend line and forecast dates for each scenario.
- [ ] **4. Superannuation projection.** Set separate balances, annual contributions and return assumptions for two household members. Show each member's projected balance at retirement.
- [ ] **5. AI dashboard questions and widget creation.** Start with “Which bills are still unpaid this month?” Then support “If I put an extra $500 into the offset each month, when will it cover the remaining mortgage? Add the result to my dashboard.” AI calls the backend to run the calculation and previews the widget. After the user confirms, save it through the standard widget creation flow.
- [ ] **6. Demo polish.** Verify page refresh, mobile layout, one-click reset and session isolation. Prepare a sample flow visitors can complete in a few minutes.
- [ ] **7. Follow-up features based on testing.** Consider CSV import with preview, field mapping and duplicate handling. Keep uploaded source files outside the JSON. Revisit SQLite once query needs and data volume are clearer.

## Technical references

- [PDF analysis and credit card statements](../features/CREDIT_CARDS.md)
- [React Grid Layout drag-and-drop demo](https://react-grid-layout.github.io/react-grid-layout/examples/00-showcase.html)
- [shadcn/ui dashboard example](https://ui.shadcn.com/blocks/dashboard)
- [Recharts responsive chart container](https://recharts.github.io/en-US/api/ResponsiveContainer/)
