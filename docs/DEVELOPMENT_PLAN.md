# Development priorities

[简体中文](DEVELOPMENT_PLAN.zh-CN.md)

The current milestone is a repeatable **Credit Cards** demo. The PDF upload, extraction, reconciliation, category editing and description-rule flows are implemented. [Implementation details](DOCUMENT_ANALYSIS.md)

- [ ] Confirm the existing GitHub Actions workflow passes on the current changes. Decide how to package a repeatable demo.
- [ ] Run the full flow with two fictional statements. Analyse the first PDF, inspect balances and page references, edit one transaction, apply a merchant description rule, then verify the rule on the second PDF. Reload to confirm persistence.
- [ ] Evaluate the real model against annotated PDFs. Record missed or duplicate rows, exact amount and debit/credit accuracy, category corrections and balance differences.
- [ ] Record a short walkthrough and add it to the README when available.

The **Finance** page totals monthly spending from saved statements and manual expenses, including repeating ones. [Finance](FINANCE.md) The **Assistant** records manual expenses from chat after confirmation and answers questions about spending and documents. [Assistant](ASSISTANT.md) The **Assets & Liabilities** page records dated account balances and charts net worth. [Assets and liabilities](ASSETS.md) Next: income and home loan offset payoff simulation using real monthly spending, exposed to the Assistant as tools.

The broader [family finance dashboard](FAMILY_FINANCE_DASHBOARD.md), including mortgage offset and superannuation projections, is a later milestone. For the original product scope, see the [initial specification](SPEC.md).
