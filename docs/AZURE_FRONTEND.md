# Deploy the frontend to Azure

[简体中文](AZURE_FRONTEND.zh-CN.md)

The production Docker image runs in Azure Container Apps in Australia East by default. The Consumption profile uses 0.25 vCPU and 0.5 GiB RAM per replica, with a range of zero to one replica. Azure provides an HTTPS address on `azurecontainerapps.io`. The first visit after scaling to zero can take longer.

Container Apps shares the subscription's monthly grants of two million requests, 180,000 vCPU-seconds, and 360,000 GiB-seconds. GHCR currently provides free container image storage and transfer. Key Vault operations and GitHub Actions usage follow their own pricing. The app uses streamed logs.

[Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing) · [GHCR billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages) · [Key Vault pricing](https://azure.microsoft.com/en-au/pricing/details/key-vault/)

## First deployment

1. Finish the [infrastructure CD bootstrap](AZURE_INFRASTRUCTURE_CD.md#authorize-infrastructure-cd). The Azure owner runs that bootstrap once, and GitHub Actions manages the frontend resources.
2. In GitHub **Actions → Deploy Azure frontend**, run the workflow on `main` with `AZURE_FRONTEND_APP` unset if no initial image has been published yet. The workflow builds the image, waits for the homepage, and publishes it to private GHCR. Copy the image reference by digest from the workflow summary.
3. Create a GitHub personal access token (classic) with `read:packages` for an account with access to the package. In the Azure portal, store the token directly in the bootstrapped Key Vault as `ghcr-pull-token`. Get the Key Vault name with `terraform -chdir=infra/azure-bootstrap output -raw frontend_key_vault_name`.
4. Set `AZURE_FRONTEND_IMAGE` to the digest reference and `AZURE_GHCR_USERNAME` to the token owner's GitHub username in repository Actions **Variables**. Run **Deploy Azure infrastructure** on `main`. It plans and applies the initial frontend, checks the HTTPS homepage, and displays the URL and frontend Actions variables in its run summary.
5. Add the frontend app name, resource group, and client ID from that summary to the repository's Actions variables. Subsequent frontend changes entering `main` rebuild and update the app via OIDC. Terraform owns the app configuration and frontend delivery owns later image revisions.

## Run the production image locally

```sh
docker build -f frontend/Dockerfile.production -t myprivateai-frontend frontend
docker run --rm -p 127.0.0.1:8080:8080 myprivateai-frontend
```

Open [the frontend](http://127.0.0.1:8080/). On Azure, wake the app by opening its HTTPS URL, then use Portal **Console** or `az containerapp exec --name <app> --resource-group <group>` to inspect the running container.

## Connect the backend later

Deploy FastAPI, the database, and PDF Blob Storage separately. The frontend-only deployment provides the workspace UI. Uploads, analysis, and statement data require the backend. Configure authenticated access before connecting an API with real statements.

Set the API origin in the GitHub repository variable `MYPRIVATEAI_API_PROXY_TARGET` for the build-time rewrites and in the Terraform variable `backend_origin` for server-side reads. Use a separate backend identity and vault to inject `MYPRIVATEAI_LLM_API_KEY` from Key Vault.
