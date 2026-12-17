# Roadmap

[简体中文](ROADMAP.zh-CN.md)

The goal is one closed loop: from a bank statement, to real monthly spending, to when the home loan is paid off. The app is built for household use first and as a portfolio project second.

## Done

- **Documents and Credit Cards:** PDF upload, page-by-page extraction, reconciliation, category editing and description rules. [Details](features/CREDIT_CARDS.md)
- **Overview and Spending:** an introduction page, plus spending from statements and manual expenses (including repeating ones) with filters. [Details](features/FINANCE.md)
- **Net worth and Home loan:** dated account balances, month-end net worth, and the mortgage and offset on their own page. [Details](features/ASSETS.md)
- **Assistant:** a tool-calling chat that answers spending and document questions and records expenses after confirmation. [Details](features/ASSISTANT.md)
- **Platform:** guest and OIDC accounts, SQLite or PostgreSQL with pgvector, OpenAI or Ollama, CI, end-to-end tests and Azure delivery.

## Now: evaluation and demo

- [x] **Extraction evaluation.** 8 synthetic statements, one command, results in [Extraction evaluation](ai/EXTRACTION_EVALUATION.md).
- [x] **Keep column positions in extraction.** Statement analysis reads rows laid out by word position; all 142 evaluation amounts are now exact.
- [ ] **Compare models.** Run the evaluation with a smaller hosted model and a local Ollama model, and compare accuracy, latency and tokens.
- [x] **Assistant evaluation.** 17 questions over fictional data, results in [Assistant evaluation](ai/ASSISTANT_EVALUATION.md).
- [ ] **Retrieval evaluation.** Labelled questions measuring recall at k and whether citations support the answer.
- [ ] **Repeatable demo.** Run the full flow with two fictional statements: analyse the first, edit a transaction, apply a description rule, then check the rule on the second and reload. Record a short walkthrough for the README.

## Next: home loan simulation

- [x] Income and home loan offset payoff simulation using real monthly spending and the mortgage and offset balances shown on the Home loan page. [Details](features/ASSETS.md#payoff-simulation)
- [ ] Expose the simulation, net worth and balance updates to the Assistant as tools, so it can answer "If I add $500 a month to the offset, when is the loan covered?".
- [ ] Read credit card debt from uploaded statements instead of entering it by hand.

## Later

- Superannuation projections for each household member.
- Bills and due dates.
- Assistant improvements: saved conversations, streamed replies and a chat panel on every page.
- A configurable dashboard. See the archived [family finance dashboard plan](archive/FAMILY_FINANCE_DASHBOARD.md).

The original product scope is in the archived [initial specification](archive/SPEC.md).
