# MyPrivateAI

[简体中文](README.zh-CN.md)

MyPrivateAI is a local-first app for making bank PDF statements usable. Upload a credit card statement, review the extracted transactions against the original PDF, and build spending rules that carry forward to future statements.

## What you can do

- **Documents** detects document types and shows extracted bill details, page references and balance differences.
- **Overview** introduces the app, lists the getting-started steps and links to every feature.
- **Spending** totals spending by calendar month and category, combining credit card statements with manual expenses, and filters by months, source and category. Its pages:
  - **Credit cards** saves recognised statements as drafts. Browse transactions by date or category and change one transaction's category.
  - **Manual expenses** records cash, transfers and direct debits, one-off or repeating weekly, fortnightly, monthly, quarterly, twice a year or yearly.
  - **Categories** edits the category list and moves a bank description to a category across statements.
- **Home loan** shows the mortgage, the offset and what is owed after the offset, with their history, and simulates when the offset covers the loan and when it is paid off.
- **Net worth** records what you own and owe as dated balances and charts net worth at each month end.
- **Assistant** is a chat that records manual expenses, answers questions about monthly spending and cites indexed PDFs. Any change it proposes is saved only after you confirm it.

## How it uses AI

- **Statement extraction:** a chat model turns each PDF page into typed transactions. Code then validates the schema, matches every row to text on its page and reconciles balances in integer cents. Results are drafts for you to review.
- **Tool-calling assistant:** a small agent loop written without a framework. Tools have Pydantic-validated arguments, the model never computes totals itself, and every write waits for your confirmation.
- **RAG with citations:** page-aware chunks in Chroma or pgvector, filtered to your own documents, with answers citing file and page.
- **Provider choice:** OpenAI or a local Ollama model, set separately for chat and embeddings.

- **Measured:** on 8 synthetic statements (142 transactions) the extraction finds every row with every amount exact. The first run's one sign error, caught by reconciliation, was fixed by keeping column positions. [Extraction evaluation](docs/ai/EXTRACTION_EVALUATION.md)
- **Assistant checked:** 17 fixed questions cover recording expenses, asking for missing details, answering from data and documents, and not inventing figures. All 51 answers passed after the evaluation exposed a vague tool description. [Assistant evaluation](docs/ai/ASSISTANT_EVALUATION.md)

[AI design](docs/ai/AI_DESIGN.md) explains each model call and the checks around it.

## Run the app

Install Docker Desktop or Docker with Compose. Copy the example configuration if you are setting up the project for the first time. For OpenAI, add your API key and select a model available to your account. [Configuration example](.env.example) · [Local model setup](docs/ai/LOCAL_MODELS.md)

```bash
test -f .env || cp .env.example .env
docker compose up --build
```

Open [MyPrivateAI](http://127.0.0.1:5173/), go to **Documents**, and upload a text-based credit card statement. In **Spending → Credit cards**, open the saved draft, and use **Spending → Categories** to define reusable rules. Use fictional or redacted PDFs for a public demo.

By default, original PDFs and saved records live in the local Docker volume. With OpenAI configured, the backend sends extracted page text for analysis. Search indexing and Q&A use their configured providers. [Architecture and data flow](docs/ARCHITECTURE.md)

## Documentation

| Start here | |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | Components, API paths, storage and data flow |
| [AI design](docs/ai/AI_DESIGN.md) | Extraction, assistant, RAG, providers, guardrails and evaluation |
| [Tech stack](docs/TECH_STACK.md) | Languages, frameworks, AI, testing and cloud |
| [Developer guide](docs/DEVELOPMENT.md) | Local setup, tests, CI and troubleshooting |
| [Roadmap](docs/ROADMAP.md) | What is done and what comes next |

All feature, AI and deployment guides are listed in the [documentation index](docs/README.md).

## License

[MIT](LICENSE)
