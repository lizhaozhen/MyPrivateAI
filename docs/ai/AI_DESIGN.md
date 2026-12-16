# AI design

[简体中文](AI_DESIGN.zh-CN.md)

MyPrivateAI uses language models in three places. In each, the model proposes and ordinary code checks, computes and saves. The model never does arithmetic on the user's money and never writes data on its own.

| Where | What the model does | What code does around it |
| --- | --- | --- |
| Statement extraction | Classifies the PDF and turns each page into structured transactions | Validates the schema, matches excerpts to the page, reconciles balances in cents, applies the user's category rules |
| Assistant | Chooses tools and writes the reply | Validates tool arguments, scopes data to the signed-in customer, runs calculations, waits for the user to confirm writes |
| Document Q&A (RAG) | Answers from retrieved passages with bracket citations | Chunks, embeds, filters by owner, ranks by vector distance, returns page references |

## Statement extraction

[Code](../../backend/app/billing/extraction.py) · [Feature doc](../features/CREDIT_CARDS.md)

1. PyMuPDF extracts text locally, page by page. Statement analysis gets each page as rows that keep column positions, so debit and credit columns keep their meaning. Scanned PDFs are not supported yet.
2. The first two pages decide the document type: credit card statement, bill, résumé, identity document or other.
3. For statements and bills, each page is extracted separately into Pydantic models, with amounts in integer cents and dates as `YYYY-MM-DD`. Page-by-page calls keep each response small and tie every row to a page.
4. The prompt treats the document as untrusted data, tells the model to ignore instructions inside it and not to return card or account numbers.
5. A response that fails schema validation is retried once with a stricter instruction. When OpenAI stops at its output limit, the call is retried with a larger limit.
6. Each row's excerpt must appear on its source page. The backend computes `closing − (opening + net transactions)`. A zero difference confirms the totals, not every row, so results are saved as drafts for review.
7. Categories come from the user's own catalogue. An unknown category becomes Others, and the user's description rules override the model's suggestion.

## Assistant

[Code](../../backend/app/assistant) · [Feature doc](../features/ASSISTANT.md)

The assistant is a small tool-calling loop written without an agent framework:

- **Tools are typed.** Each tool has a name, a description, a Pydantic argument model and a kind (read or write). The JSON schema the model sees is generated from the same model that validates its call. Validation errors go back to the model so it can correct itself or ask the user.
- **The loop is bounded.** At most 6 model rounds per message. The browser sends the conversation, so the server keeps no chat state.
- **Calculations live in tools.** Monthly totals, schedules and monthly equivalents come from the same backend functions the pages use, so the model reports figures instead of computing them.
- **Writes need a person.** A write tool only stores a proposed action. The page shows it as a card, and confirming runs exactly the stored arguments. Actions are per customer, expire after an hour and cannot run twice.
- **Identity never comes from the model.** The customer is taken from the session, never from tool arguments.

Retrieved document text also reaches the model through `search_documents`. Because every write still needs a confirmation the user sees, an instruction hidden in a PDF cannot change data on its own.

## Retrieval and Q&A

[RAG pipeline](RAG.md)

Pages are split into 900-character chunks with 120 characters of overlap, never crossing a page. A `VectorIndex` interface has two implementations: Chroma for local installs and pgvector on PostgreSQL. Each embedding model gets its own collection, so changing models never mixes vectors. Searches are filtered to the customer's documents before ranking. Answers cite passages as `[1]`, `[2]` with file name and page.

## Model providers

[Provider code](../../backend/app/providers) · [Local models](LOCAL_MODELS.md)

Chat and embeddings are configured separately. OpenAI (Responses API and embeddings) is the default, and Ollama can run either or both locally. [`tool_chat.py`](../../backend/app/providers/tool_chat.py) turns one neutral message format into OpenAI function calls or Ollama tools, so the assistant code does not depend on a provider. Each call logs its token counts and provider errors log a code; neither includes prompts or document content.

## Testing

- Unit tests replace the model with scripted responses to cover extraction, retries, reconciliation, tool validation, confirmation, customer isolation and the step limit.
- Playwright end-to-end tests run the real frontend and backend against a [fake model server](../../e2e/fake_model/server.py), so they are deterministic and free.

These tests check the code around the model, not the model's accuracy.

## Evaluation

[Extraction evaluation](EXTRACTION_EVALUATION.md) runs the real extraction code on 8 synthetic statements with known answers. With `gpt-6-luna`, it finds all 142 transactions with every amount exact. The first run's one sign error came from a credit column that plain text extraction flattened; keeping column positions fixed it.

[Assistant evaluation](ASSISTANT_EVALUATION.md) asks the real tool-calling loop 17 fixed questions over fictional data, 3 times each. It found that a vague `list_manual_expenses` description sent questions about recorded bills to document search; after rewriting the description, 51 of 51 answers passed. It also checks that the assistant asks for a missing amount or date, never claims an expense is saved, and ignores instructions hidden in documents.

Still planned, tracked in the [roadmap](../ROADMAP.md):

- **Retrieval:** recall at k on labelled questions and whether citations support the answer.
