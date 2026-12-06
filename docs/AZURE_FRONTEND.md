# Deploy the frontend to Azure

[简体中文](AZURE_FRONTEND.zh-CN.md)

The production Docker image runs in Azure Container Apps in Australia East by default. The Consumption profile uses 0.25 vCPU and 0.5 GiB RAM per replica, with a range of zero to one replica. Azure provides an HTTPS address on `azurecontainerapps.io`. The first visit after scaling to zero can take longer.

Container Apps shares the subscription's monthly grants of two million requests, 180,000 vCPU-seconds, and 360,000 GiB-seconds. GHCR currently provides free container image storage and transfer. Key Vault operations and GitHub Actions usage follow their own pricing. The app uses streamed logs.

[Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing) · [GHCR billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages) · [Key Vault pricing](https://azure.microsoft.com/en-au/pricing/details/key-vault/)

## First deployment

1. Sign in with Azure CLI and select the subscription. Register `Microsoft.App`, `Microsoft.KeyVault`, and `Microsoft.ManagedIdentity` if needed. Use an account that can create the resources and assign Azure roles.
2. In `infra/azure-frontend`, create `terraform.tfvars` with `subscription_id`, a globally unique `key_vault_name`, and the GitHub OIDC subject `github_oidc_subject = "repo:lizhaozhen@3349789/MyPrivateAI@1473828595:ref:refs/heads/main"`. This repository uses GitHub's [immutable subject format](https://docs.github.com/en/actions/reference/security/oidc#immutable-subject-claims). If you deploy a different repository, use the exact subject GitHub issues for its `main` branch. Run `terraform init`, `terraform plan`, and `terraform apply` to create the environment, Key Vault, and identities. Keep local Terraform state outside version control.
3. With the workflow on `main` and `AZURE_FRONTEND_APP` unset in the GitHub repository's Actions variables, manually run **Deploy Azure frontend**. It builds the image, waits for the container's homepage, and publishes the image to private GHCR. Copy the image reference by digest from the run summary.
4. Create a GitHub personal access token (classic) with `read:packages` for an account that can read the package. Enter its value directly in the Azure portal as the Key Vault secret `ghcr-pull-token`. Add `ghcr_username` for that account and `frontend_image` for the image reference to `terraform.tfvars`. Run `terraform plan` and `terraform apply` again.
5. Run `terraform output -json github_actions_variables` and add the five outputs as GitHub repository Actions variables. Run the workflow again or merge a frontend change to `main`. GitHub uses OIDC to deploy the image by digest and waits for the revision and HTTPS homepage. Get the URL from the workflow summary or `terraform output -raw frontend_url`.

Keep `frontend_image` set in Terraform after the initial deployment. CD owns the running image, and Terraform owns the app configuration.

## Run the production image locally

```sh
docker build -f frontend/Dockerfile.production -t myprivateai-frontend frontend
docker run --rm -p 127.0.0.1:8080:8080 myprivateai-frontend
```

Open [the frontend](http://127.0.0.1:8080/). On Azure, wake the app by opening its HTTPS URL, then use Portal **Console** or `az containerapp exec --name <app> --resource-group <group>` to inspect the running container.

## Connect the backend later

Deploy FastAPI, the database, and PDF Blob Storage separately. The frontend-only deployment provides the workspace UI. Uploads, analysis, and statement data require the backend. Configure authenticated access before connecting an API with real statements.

Set the API origin in the GitHub repository variable `MYPRIVATEAI_API_PROXY_TARGET` for the build-time rewrites and in the Terraform variable `backend_origin` for server-side reads. Use a separate backend identity and vault to inject `MYPRIVATEAI_LLM_API_KEY` from Key Vault.
