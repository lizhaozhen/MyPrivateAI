# Guest and OIDC accounts

[简体中文](ACCOUNTS.zh-CN.md)

## Sign in or continue as a guest

The first successfully saved PDF creates a guest customer. Opening the app, preparing an upload, and rejecting a PDF leave the customer table unchanged. Use the same browser and Web address to keep the guest session. A guest session lasts up to one year. A pending upload session expires after 15 minutes. Clearing the session cookie before signing in removes that browser's access to the guest library.

Click **Sign in with Google** in the upper-right corner to go directly to Google when Google is configured. For other OIDC providers, **Sign in** goes directly to the configured provider. From a guest session, signing in with a new OIDC identity keeps the guest library. If the identity already belongs to another customer, sign in through a separate browser profile to keep the existing guest library available. **Sign in** describes guest mode when OIDC is unconfigured. Registered sessions last up to 30 days and **Sign out** revokes the current session.

The hosted app displays this notice before sign-in and upload.

> MyPrivateAI is a personal experimental project. The hosted version is provided as is and may be unavailable. Data security and recovery are not guaranteed. Please upload only synthetic or redacted test files and avoid uploading real financial statements, identity documents, or other sensitive information.

## Storage and access

| Table | Purpose |
| --- | --- |
| `customers` | Stable customer ID, guest or registered state, and creation and registration timestamps |
| `customer_oidc_identities` | Unique OIDC issuer and subject bound to one customer |
| `customer_sessions` | Hashed session credential, customer when assigned, expiration and revocation |
| `documents` | Each PDF, its page chunks and linked credit card records belong to its customer |
| `billing_categories` | One set of category names and merchant rules per customer |

FastAPI resolves the customer from an HTTP-only cookie. It applies the same ownership boundary to listing, deletion, indexing, statement edits, Q&A and job autofill. PostgreSQL filters pgvector queries through the document owner. Local Chroma uses a pre-query filter of the customer's document IDs from SQLite, including IDs from an imported library. State-changing browser requests must come from a configured origin. HTTPS deployments use secure cookies.

## API rate and concurrency limits

FastAPI checks a shared limit before reading the request body. SlowAPI supplies the rate counters, and the API middleware controls concurrency. For uploads and processing, the middleware also checks the verified customer ID when the request has an active customer session. Attempts that reach these checks can count even when the request fails. Health, readiness and `OPTIONS` requests are exempt.

| Requests | Per backend process per minute | Per customer per minute | Concurrent per process |
| --- | ---: | ---: | ---: |
| Prepare a guest session, start OIDC sign-in, or handle its callback | 30 | — | — |
| Upload a PDF, including upload with analysis | 18 | 6 | 2 |
| Analyze a PDF, index, search, ask a question, send an Assistant message, or suggest autofill values | 30 | 10 | 2 |
| Other API requests, including sign-out | 300 | — | — |

Uploading with analysis uses both budgets. An Assistant message can make several model calls, so it uses the processing budget; confirming or cancelling a card uses the general budget. A guest's first upload and requests with no active customer count against the shared budgets. Rejected requests return `429` with `Retry-After` in seconds. The web app and the Chrome extension show this wait time instead of a generic error. The HTTP log records the affected group without including the session credential or customer ID. Counters use fixed one-minute windows in backend memory and reset when the process restarts. Requests share the process budget regardless of forwarded IP headers. If the service adds workers or replicas, use a shared limiter to enforce a single service-wide budget.

## Enable OIDC

Use one confidential OIDC web client that supports the authorization-code flow with PKCE. Register the callback at the browser-facing origin, for example `http://127.0.0.1:5173/api/auth/callback` for local testing or `https://your-app.example/api/auth/callback` for hosting. Use the same host throughout the flow. The identity provider must allow the selected callback. The backend validates the signed ID token and uses its issuer and subject as the account identity. [Authlib web client documentation](https://docs.authlib.org/en/stable/oauth2/client/web/index.html)

| Backend setting | Value |
| --- | --- |
| `MYPRIVATEAI_PUBLIC_ORIGIN` | Browser-facing origin, such as `http://127.0.0.1:5173`. Azure requires an HTTPS origin. |
| `MYPRIVATEAI_OIDC_DISCOVERY_URL` | Provider's HTTPS OpenID Connect discovery URL |
| `MYPRIVATEAI_OIDC_CLIENT_ID` | OIDC web client ID |
| `MYPRIVATEAI_OIDC_CLIENT_SECRET` | Provider-issued credential for that client |
| `MYPRIVATEAI_OIDC_STATE_SECRET` | Private random value of at least 32 characters used for the short-lived sign-in state cookie |

Leave the OIDC settings empty to run as a guest locally. On Azure, set GitHub variables `AZURE_BACKEND_OIDC_DISCOVERY_URL` and `AZURE_BACKEND_OIDC_CLIENT_ID`, and create `oidc-client-secret` and `oidc-state-secret` in the backend Key Vault. Apply the infrastructure configuration before rolling out the account-enabled backend image to an existing Azure app. Infrastructure deployment uses the frontend Container App domain by default. Set `AZURE_BACKEND_PUBLIC_ORIGIN` for a custom HTTPS domain. [Azure backend deployment](../deployment/AZURE_BACKEND.md)

## Assign an older installation's records

Back up the database and PDF storage together before updating. The upgrade holds existing documents and category rules under an inaccessible customer until an administrator assigns them. The original PDF paths and document IDs carry forward. Sign in or upload one synthetic PDF in the intended browser to create the receiving customer. Before creating custom categories, read its ID at `/api/me` on the app's origin. From the backend environment connected to that database, run the assignment once with that ID.

```sh
python -m app.customers.legacy <customer-id>
```

On Azure, use an authorized backend console or equivalent backend environment with the database configuration. If the destination already has custom category settings, the command exits without assigning the documents when the old account also has settings. Check the resulting document list, billing categories and indexed search in the receiving browser.
