# Documentation

[简体中文](README.zh-CN.md)

Start with the [architecture](ARCHITECTURE.md) for how the parts fit together, then [AI design](ai/AI_DESIGN.md) for how the app uses language models.

## Overview

| Document | What it covers |
| --- | --- |
| [Architecture](ARCHITECTURE.md) | Components, API paths, storage and where data goes |
| [AI design](ai/AI_DESIGN.md) | Statement extraction, the tool-calling assistant, RAG, model providers and guardrails |
| [Tech stack](TECH_STACK.md) | Every technology used and what it does here |
| [Developer guide](DEVELOPMENT.md) | Local setup, code layout, tests, CI, migrations and troubleshooting |
| [Roadmap](ROADMAP.md) | What is done, what is next and what is planned later |

## Features

| Document | What it covers |
| --- | --- |
| [Documents and credit cards](features/CREDIT_CARDS.md) | PDF upload, extraction, reconciliation, categories and description rules |
| [Overview and Spending](features/FINANCE.md) | Page layout, the Overview, monthly spending, filters, manual expenses and repeat schedules |
| [Net worth and Home loan](features/ASSETS.md) | Accounts, balance history, net worth and the home loan page |
| [Assistant](features/ASSISTANT.md) | Chat, tools and confirming changes |
| [Guest and OIDC accounts](features/ACCOUNTS.md) | Sessions, sign-in, data ownership and rate limits |
| [Chrome extension](features/CHROME_EXTENSION.md) | Job application autofill from indexed profile documents |

## AI

| Document | What it covers |
| --- | --- |
| [AI design](ai/AI_DESIGN.md) | Overview of every model call and the checks around it |
| [Extraction evaluation](ai/EXTRACTION_EVALUATION.md) | Synthetic statements, scoring and current results |
| [Assistant evaluation](ai/ASSISTANT_EVALUATION.md) | Fixed questions for the tool-calling assistant, checks and results |
| [RAG pipeline](ai/RAG.md) | Chunking, embeddings, vector indexes and retrieval |
| [Local models](ai/LOCAL_MODELS.md) | Running chat and embeddings with Ollama |

## Deployment

| Document | What it covers |
| --- | --- |
| [Azure infrastructure](deployment/AZURE_INFRASTRUCTURE.md) | Terraform state, bootstrap identities and infrastructure CD |
| [Azure frontend](deployment/AZURE_FRONTEND.md) | Deploying the Next.js image to Container Apps |
| [Azure backend](deployment/AZURE_BACKEND.md) | Blob Storage, PostgreSQL with pgvector, model settings and backend CD |

## Archive

Earlier plans, kept for reference. They do not describe the current system.

- [Initial specification](archive/SPEC.md)
- [Family finance dashboard plan](archive/FAMILY_FINANCE_DASHBOARD.md)

## Writing docs

Every document has an English file and an equivalent Chinese file ending in `.zh-CN.md`. Update both in the same change as the code they describe. Feature docs describe behaviour first, then API paths, then implementation and tests.
