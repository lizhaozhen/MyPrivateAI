# Backend storage and Azure delivery

[简体中文](AZURE_BACKEND.zh-CN.md)

## Choose storage and database independently

| Setting | Local default | Azure |
| --- | --- | --- |
| `MYPRIVATEAI_PDF_STORAGE` | `local`, PDFs under `MYPRIVATEAI_DATA_DIR/documents` | `azure`, with `MYPRIVATEAI_BLOB_ACCOUNT_URL` and `MYPRIVATEAI_BLOB_CONTAINER` |
| `MYPRIVATEAI_DATABASE_URL` | Empty, using SQLite for documents and bills and Chroma for embeddings | A PostgreSQL connection URL, using Azure Database for PostgreSQL Flexible Server with pgvector |

Set the options in the backend environment and restart the app. Docker Compose forwards them, as shown in [the example configuration](../../.env.example). For native development with Azure Blob, sign in with `az login` using an identity with **Storage Blob Data Contributor** on the documents container. Container Apps uses its assigned managed identity. Compose can use an Azure service principal through the SDK environment variables shown in the example.

In FastAPI, `Depends(get_pdf_storage)` fills the storage parameter on document routes. The factory selects an implementation of the `PdfStorage` protocol. This is the equivalent of injecting an interface into a C# endpoint. FastAPI tests can swap the factory via `app.dependency_overrides`. Repository functions use the shared `database()` transaction context, which selects SQLite or psycopg from the configured URL.

Uploads always parse a temporary PDF. Reanalysis reads the original from the selected store. PostgreSQL persists document metadata, text chunks, statements, categories, and embeddings. Switching providers opens the configured stores. Existing records require a separate migration, with PDFs and database records moved together. Reindex documents after changing embedding providers or migrating an existing Chroma library to PostgreSQL.

## Verify the pull request

Open a pull request and wait for CI to pass. CI exercises SQLite and a disposable pgvector database, builds the Docker images, and validates both Terraform stacks with the remote state backend disabled.

## First Azure deployment

1. Apply the [infrastructure bootstrap](AZURE_INFRASTRUCTURE.md) with `enable_backend = true` in the local bootstrap variables. This creates separate backend deploy and runtime identities and a backend Key Vault. Find the vault name with `terraform -chdir=infra/azure-bootstrap output -raw backend_key_vault_name`.
2. Create or select an Azure Database for PostgreSQL Flexible Server. Create an application database and a dedicated login with permission to create tables in its schema. Allowlist `vector` in the server parameter `azure.extensions`, then run `CREATE EXTENSION IF NOT EXISTS vector;` in the application database as an administrator. Follow the [PostgreSQL networking setup](#postgresql-networking). [Enable pgvector on Azure](https://learn.microsoft.com/en-us/azure/postgresql/extensions/how-to-use-pgvector)
3. In the backend Key Vault, set `database-url` to the application's PostgreSQL URL and `ghcr-pull-token` to a classic PAT with `read:packages` for the account configured in `AZURE_GHCR_USERNAME`. That account needs read access to the backend GHCR package. Use TLS hostname verification for the PostgreSQL URL, for example `postgresql://USER:PASSWORD@SERVER.postgres.database.azure.com:5432/DATABASE?sslmode=verify-full&sslrootcert=/etc/ssl/certs/ca-certificates.crt`. Percent-encode special characters in the username and password. [Azure PostgreSQL TLS configuration](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/how-to-connect-tls-ssl)
4. On GitHub, run **Deploy Azure backend** on `main` with `AZURE_BACKEND_APP` unset to build, test and publish the initial backend image. Copy the digest reference in the run summary into the repository Actions variable `AZURE_BACKEND_IMAGE`. Keep the existing `AZURE_FRONTEND_IMAGE` and `AZURE_GHCR_USERNAME` configured.
5. Run **Deploy Azure infrastructure** on `main`. Terraform creates the internal backend Container App in the existing environment, a Storage Account with private `documents` and `build-sources` containers, and the required scoped role assignments. Allow time for Azure RBAC to propagate. Add the four backend Actions variables printed in the run summary. Then run **Deploy Azure backend** again on `main` to archive the Dockerfile and verify the configured deployment.

The backend uses 0.5 vCPU and 1 GiB RAM on the Consumption profile, with a range of zero to one replica. Keep the origin internal. Connecting a public frontend proxy makes the backend routes reachable through that proxy. The frontend proxy supports private customer sessions, guest uploads and optional OIDC sign-in. Configure the public origin and assign any legacy records before opening the test deployment. [Account setup](../features/ACCOUNTS.md)

## Scale to zero and cold starts

| Setting | Value | Where |
| --- | --- | --- |
| Replicas | `min_replicas = 0`, `max_replicas = 1` | [`backend_app.tf`](../../infra/azure-app/backend_app.tf) |
| Readiness | One successful `GET /api/ready`, checked every 10 seconds, up to 12 failures | [`backend_app.tf`](../../infra/azure-app/backend_app.tf) |
| Server-rendered page requests | 60-second timeout | [`serverApi.ts`](../../frontend/src/lib/serverApi.ts) |
| Proxied `/api/*` requests | 60-second `proxyTimeout` | [`next.config.mjs`](../../frontend/next.config.mjs) |

Azure stops the backend after about five minutes without requests (the 300-second cooldown). The next request starts a container and waits for it, so the first page after a quiet period is slow. If the start takes longer than 60 seconds, reload the page. In-memory rate-limit counters reset when the backend stops. Documents, bills and sessions are stored outside the container.

The backend previously kept one replica running. From 6 December 2026 to 1 January 2027 that idle time cost A$16.42 of the A$16.66 Container Apps bill, and the backend received no requests after 17 December. To trade that cost for faster first visits, set `min_replicas = 1`.

## PostgreSQL networking

Keep the existing PostgreSQL IP allowlist for now. It adds no monthly network charge. Allow only the addresses in the backend Container App's ARM property `properties.outboundIpAddresses` and the IPs needed for administration. Leave **Allow public access from any Azure service within Azure to this server** off. Azure can change the app's outbound IPs. Refresh the allowlist if the address list changes, then check `GET /api/ready` from inside Azure. [Container Apps networking](https://learn.microsoft.com/en-us/azure/container-apps/networking) · [PostgreSQL firewall rules](https://learn.microsoft.com/en-us/azure/postgresql/security/security-firewall-rules)

Defer private networking until the project needs a stable private connection. Reuse the existing PostgreSQL server. Create a Container Apps environment integrated with a VNet and configure a PostgreSQL Private Endpoint and private DNS. Verify `GET /api/ready` in the new environment, then cut over before disabling PostgreSQL public access. Verify the frontend can still reach the backend if it uses the internal API origin. [Container Apps VNet setup](https://learn.microsoft.com/en-us/azure/container-apps/custom-virtual-networks) · [PostgreSQL Private Endpoint](https://learn.microsoft.com/en-us/azure/postgresql/network/how-to-networking-servers-deployed-public-access-add-private-endpoint)

In December 2026, estimated monthly network charges in Australia East were A$17–23 for the private setup while the Standard Load Balancer free grant covers usage, and A$45–50 at retail rates. The range reflects an internal or external Container Apps environment. A NAT Gateway with its own static public IP was about A$55 per month before Container Apps networking charges. Estimates assume 730 hours and exclude usage-based charges. [Azure free services](https://azure.microsoft.com/en-au/pricing/free-services/) · [Private Link pricing](https://azure.microsoft.com/en-au/pricing/details/private-link/) · [NAT Gateway pricing](https://azure.microsoft.com/en-au/pricing/details/azure-nat-gateway/)

## Configure production OpenAI

Set the nonsecret values in GitHub **Settings → Secrets and variables → Actions → Variables**.

| Variable | Value |
| --- | --- |
| `AZURE_BACKEND_LLM_MODEL` | `gpt-6-luna` for analysis and answer generation |
| `AZURE_BACKEND_EMBEDDING_MODEL` | `text-embedding-3-small` for document indexing and search |
| `AZURE_BACKEND_MODEL_ENABLED` | Set to `true` after saving `llm-api-key` in the backend Key Vault |

An empty model variable uses the backend image default. Create `llm-api-key` directly in the backend Key Vault with the production OpenAI API key. Terraform injects the reference as `MYPRIVATEAI_LLM_API_KEY`, and the Container App resolves it with its runtime identity. Run **Deploy Azure infrastructure** on `main` after saving the variables. Once deployed, call `GET /api/health` internally to check `model_provider` and `model_configuration_complete`. Use a synthetic PDF to verify the model call. [OpenAI model catalog](https://developers.openai.com/api/docs/models)

## Subsequent releases

Changes to `backend/**`, the root Docker build ignore file, or either backend workflow on `main` trigger backend CD. It runs the tests with a disposable pgvector database and a test double for the Blob client, smoke-tests upload and deletion in the Docker image, and publishes the private image to GHCR. GitHub Actions then uses Azure OIDC to upload `backend/Dockerfile` to `build-sources/backend/<commit>/Dockerfile` and deploy the image by digest. The runtime identity can access the documents container. The delivery identity can access the build-sources container and update the backend app.

The revision must pass `GET /api/ready`, which checks database and PDF storage access. `GET /api/health` reports app and model configuration. Terraform owns deployment configuration, while the backend delivery workflow updates the image.
