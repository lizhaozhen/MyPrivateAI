# Roadmap

[简体中文](ROADMAP.zh-CN.md)

The goal is one closed loop: from a bank statement, to real monthly spending, to when the home loan is paid off. The app is built for household use first and as a portfolio project second.

## Done

- **Documents and Credit Cards:** PDF upload, page-by-page extraction, reconciliation, category editing and description rules. [Details](features/CREDIT_CARDS.md)
- **Finance:** monthly spending from statements and manual expenses, including repeating ones. [Details](features/FINANCE.md)
- **Assets & Liabilities:** dated account balances and month-end net worth. [Details](features/ASSETS.md)
- **Assistant:** a tool-calling chat that answers spending and document questions and records expenses after confirmation. [Details](features/ASSISTANT.md)
- **Platform:** guest and OIDC accounts, SQLite or PostgreSQL with pgvector, OpenAI or Ollama, CI, end-to-end tests and Azure delivery.

## Now: evaluation and demo

- [x] **Extraction evaluation.** 8 synthetic statements, one command, results in [Extraction evaluation](ai/EVALUATION.md).
- [ ] **Keep column positions in extraction.** Pass word positions to the model so debit and credit columns keep their sign, then rerun the evaluation.
- [ ] **Compare models.** Run the evaluation with a smaller hosted model and a local Ollama model, and compare accuracy, latency and tokens.
- [ ] **Assistant evaluation.** A fixed set of questions with expected tool calls and arguments, including cases where the amount or date is missing.
- [ ] **Retrieval evaluation.** Labelled questions measuring recall at k and whether citations support the answer.
- [ ] **Repeatable demo.** Run the full flow with two fictional statements: analyse the first, edit a transaction, apply a description rule, then check the rule on the second and reload. Record a short walkthrough for the README.

## Next: home loan simulation

- [ ] Income and home loan offset payoff simulation using real monthly spending and the mortgage and offset balances from Assets & Liabilities.
- [ ] Expose the simulation, net worth and balance updates to the Assistant as tools, so it can answer "If I add $500 a month to the offset, when is the loan covered?".
- [ ] Read credit card debt from uploaded statements instead of entering it by hand.

## Later

- Superannuation projections for each household member.
- Bills and due dates.
- Assistant improvements: saved conversations, streamed replies and a chat panel on every page.
- A configurable dashboard. See the archived [family finance dashboard plan](archive/FAMILY_FINANCE_DASHBOARD.md).

The original product scope is in the archived [initial specification](archive/SPEC.md).
