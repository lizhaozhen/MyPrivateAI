# MyPrivateAI

[简体中文](README.zh-CN.md)

MyPrivateAI is a local-first app for making bank PDF statements usable. Upload a credit card statement, review the extracted transactions against the original PDF, and build spending rules that carry forward to future statements.

## What you can do

- **Documents** detects document types and shows extracted bill details, page references and balance differences.
- **Credit Cards** saves recognised credit card statements as drafts. Browse transactions by date or category, change one transaction, or move a bank description to a category and apply the rule across statements.
- **Finance** totals spending by calendar month and category, combining saved credit card statements with manual expenses such as cash or direct debits. Manual expenses can be one-off or repeat weekly, fortnightly, monthly, quarterly, twice a year or yearly.
- **Assets & Liabilities** records what you own and owe as dated balances and charts net worth at each month end.
- **Assistant** is a chat that records manual expenses, answers questions about monthly spending and cites indexed PDFs. Any change it proposes is saved only after you confirm it.

## Run the app

Install Docker Desktop or Docker with Compose. Copy the example configuration if you are setting up the project for the first time. For OpenAI, add your API key and select a model available to your account. [Configuration example](.env.example) · [Local model setup](docs/LOCAL_MODELS.md)

```bash
test -f .env || cp .env.example .env
docker compose up --build
```

Open [MyPrivateAI](http://127.0.0.1:5173/), go to **Documents**, and upload a text-based credit card statement. In **Credit Cards**, open the saved draft and use **Manage categories** to define reusable rules. Use fictional or redacted PDFs for a public demo.

By default, original PDFs and saved records live in the local Docker volume. With OpenAI configured, the backend sends extracted page text for analysis. Search indexing and Q&A use their configured providers. [Architecture and data flow](docs/ARCHITECTURE_FLOW.md)

## Documentation

| Document | What it covers |
| --- | --- |
| [Guest and OIDC accounts](docs/USER_ACCOUNTS.md) | Guest sessions, registration, hosting and legacy data |
| [Architecture](docs/ARCHITECTURE_FLOW.md) | Components, API paths, storage and model boundaries |
| [PDF and Credit Cards implementation](docs/DOCUMENT_ANALYSIS.md) | Extraction, validation, editing and category rules |
| [Developer guide](docs/DEVELOPMENT.md) | Native setup, Docker Watch, tests, CI and troubleshooting |
| [Finance](docs/FINANCE.md) | Monthly spending, manual expenses and repeat schedules |
| [Assistant](docs/ASSISTANT.md) | Chat, tools, confirming changes and adding tools |
| [Assets and liabilities](docs/ASSETS.md) | Accounts, balance history and net worth |
| [Development priorities](docs/DEVELOPMENT_PLAN.md) | Credit Cards polish, evaluation and demo delivery |

[Deploy the frontend to Azure](docs/AZURE_FRONTEND.md) · [Deploy the backend to Azure](docs/AZURE_BACKEND.md)
