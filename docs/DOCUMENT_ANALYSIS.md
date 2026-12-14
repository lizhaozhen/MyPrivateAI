# PDF Analysis and Credit Card Statements

[简体中文](DOCUMENT_ANALYSIS.zh-CN.md)

## Implemented flow

| Step | Endpoint and code | Current behaviour |
| --- | --- | --- |
| Upload | [Documents routes](../backend/app/api/routes/documents.py) · [PDF storage](../backend/app/documents/service.py) | Choose PDF calls `POST /api/documents/analyze`. The backend validates the PDF, saves the source file and document record, and extracts text with page numbers. |
| Reanalyse | [Analysis entry points](../backend/app/billing/upload.py) | Analyse on an existing document calls `POST /api/documents/{document_id}/analyze` and reads the saved PDF. |
| Classify and extract | [Analysis and reconciliation](../backend/app/billing/extraction.py) · [Model client](../backend/app/providers/openai_api.py) | The configured chat model uses the first two pages to identify credit card statements, bills, résumés, identity documents and other file types. Credit card statements, bills and invoices then undergo page-by-page line-item extraction. |
| Validate and save | [Analysis and reconciliation](../backend/app/billing/extraction.py) · [Statement storage](../backend/app/billing/store.py) | The backend validates the output structure and checks whether each excerpt appears on its original page. With opening and closing balances available, it computes the difference between the closing balance and the sum of the opening balance and net transactions. Credit card statements are saved automatically as drafts for review. Reanalysing the same document updates its statement. |
| Display | [Documents preview](../frontend/src/features/documents/DocumentAnalysisPreview.tsx) · [Credit Cards dashboard](../frontend/src/features/billing/BillingDashboard.tsx) | Documents shows the latest analysis. Credit Cards loads saved statements from `GET /api/bills/statements` and displays balances, due dates, purchase totals by category and line items. |

With default Docker storage, PDFs live at `/data/documents/<document_id>.pdf`. Document types and indexing status are stored in `/data/myprivateai.sqlite3`. Credit card drafts and transactions use the `credit_card_statements` and `credit_card_transactions` tables in the same SQLite file. With Azure storage configured, Blob Storage holds PDFs and PostgreSQL stores the same statement and transaction tables. A legacy `/data/finance/statements/<document_id>.json` stays on disk until its document is deleted. Document deletion cascades to its statement and transaction rows. If analysis fails, Documents keeps the saved PDF and shows the error. The current flow supports PDFs with selectable text. Scans require OCR. When configured to use OpenAI, the analysis endpoint sends extracted text from relevant pages to the configured model. [Backend configuration](AZURE_BACKEND.md)

The existing [API tests](../backend/tests/test_document_analysis.py) use fictional PDFs and simulated model responses. They cover analysis, source matching, balance differences, document-type persistence, saving and reading statements, and updating the same statement on reanalysis. A zero balance difference confirms matching totals. Individual transactions still need to be checked against the PDF.

The analysis retries once when returned JSON fails schema validation. The OpenAI client also retries when OpenAI reports that its output token limit was reached, using a larger limit. If transaction extraction still fails, Documents shows the affected page number. Validation logs contain the page number and error type.

## Spending categories

The [category configuration](../backend/app/billing/transaction_categories.json) defines eight categories and their scope. The backend sends this list to the configured AI when extracting transactions page by page. The AI returns a `category` for purchases and refunds. The backend assigns Others when the category is missing or invalid. Repayments, fees, interest and other non-purchase activity retain their transaction types.

| Category | Examples |
| --- | --- |
| Transport & Vehicles | Public transport, rideshare, vehicle fuel, tolls, parking, registration and car insurance |
| Utilities | Electricity, water, household gas, internet and phone |
| Kids Activities & Education | School fees, tutoring, childcare, music lessons, swimming lessons and other extracurricular activities |
| Groceries | Supermarkets, fresh produce and food for home |
| Eating Out | Restaurants, cafes and takeaway |
| Health | Medication, medical visits, dental care and health insurance |
| Shopping | Clothing, electronics and identifiable general retail purchases |
| Others | Purchases with an unclear purpose or outside the categories above |

New classifications are saved with transactions in the configured database. Credit Cards uses one transaction table with Date, Description, Category and Amount. **By category** adds section headers within that table and a Total row for each group. Each total sums the signed amounts of the displayed rows in cents, so refunds reduce the applicable total. **By time** sorts newest first. The `/credit-cards` URL carries the view and the selected statement when switching views, so a reload restores both. The separate Purchases by category overview counts purchases. Refunds and repayments also appear in the transaction list. When reading older statements, Credit Cards maps their existing categories to the new set and applies local rules when a category is missing. Use **Analyse** in Documents to ask AI to recategorise a saved PDF.

The [classification tests](../backend/tests/test_transaction_categories.py) verify that AI receives the category list, validate returned categories, confirm legacy statement files are left in place, and confirm that categorisation preserves original amounts and reconciliation differences.

### Manual category editing

The Credit Cards transaction list offers a category selector for purchases and refunds in both **By time** and **By category**. Saving updates the groups and totals immediately. Amount, date and original description are read-only. The Documents preview still shows transaction type and the original page excerpt. The backend saves the category through `PATCH /api/bills/statements/{document_id}/transactions/{index}/category` and checks the original transaction identity to avoid editing the wrong row after a statement changes. Manual categories are saved in the transaction rows. Reanalysis preserves a manual category when the old and new transactions match uniquely. An edit applies to the selected transaction only.

### Category management and description rules

The Credit Cards page uses a fixed responsive layout for the statement summary, purchase totals and transaction list. Select **Manage categories** to open the separate page at `/credit-cards/categories`, then use **Back to statements** to return. Initial categories come from the backend default JSON. After the user saves changes, the catalogue and description rules live in the `billing_categories` table. Each category has a stable ID that stays the same when renamed. Users can add, rename or delete categories, with Others retained as a fallback. Transactions in a deleted category that haven't been moved fall back to Others.

Drag a description into another category or use its dropdown, then choose **Apply changes**. The rule updates all purchases and refunds in saved statements with the same description, including prior individual classifications. Matching ignores case and extra whitespace. A description with transactions in multiple categories appears in **Mixed categories** until the user decides whether to group them together. The AI receives the user's current catalogue when analysing future statements, and matching description rules override its suggestions. A later edit to one transaction takes precedence over the existing rule for that transaction.

`GET /api/bills/categories` reads the settings, and `PUT /api/bills/categories` saves the catalogue and description moves. The backend applies saved rules when reading or analysing statements and preserves original amounts and descriptions in the transaction rows. [Category management tests](../backend/tests/test_category_manager.py) cover old and new statements, individual exceptions, deletion fallback and conflicting edits.

## Monthly spending

The **Finance** page loads `GET /api/bills/monthly-summary` ([implementation](../backend/app/billing/monthly_summary.py)). The backend reads the saved statements with current category rules applied and groups transactions by the month of the transaction date, not the statement period, so a statement that spans two months contributes to both. For each month and currency it returns:

- `spending_cents`: purchases minus refunds, plus the same total by category ID;
- `fees_cents`: fees and interest;
- `payments_cents`: card repayments as a positive amount. Repayments are not spending.

A transaction with the same date, description, amount and type in two different statements, for example from overlapping statements or the same PDF uploaded twice, is counted once and reported in `duplicate_transactions`. Repeats within one statement are kept. Undated transactions are left out and counted in `undated_transactions`. The page shows the latest month, the monthly average and each month's categories. The endpoint is plain JSON so later AI questions can call it as a tool. [Tests](../backend/tests/test_monthly_summary.py)
