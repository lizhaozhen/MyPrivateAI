# Azure infrastructure CD

[简体中文](AZURE_INFRASTRUCTURE.zh-CN.md)

## Preview the Terraform state storage

`infra/azure-bootstrap` defines the storage that will hold Terraform state for the infrastructure workflow. It uses a dedicated resource group in Australia East and a private `tfstate` container in Standard locally redundant Blob Storage. Shared Key and anonymous blob access are disabled. Blob versioning is enabled, and deleted blobs are retained for seven days. AzAPI manages these resources through Azure Resource Manager without retrieving storage keys.

In the local terminal that is signed in to Azure, run:

```sh
terraform -chdir=infra/azure-bootstrap init
terraform -chdir=infra/azure-bootstrap plan
```

The bootstrap stack reads the subscription ID from its ignored `terraform.tfvars`. In a new checkout, create this file with the `subscription_id` of the intended subscription. The initial preview shows four additions: a resource group, a storage account, Blob service settings, and a container. Keep bootstrap state outside version control.

During apply, AzAPI can register `Microsoft.Storage` on a new subscription. If Azure still reports `MissingSubscriptionRegistration`, wait for registration with `az provider register --namespace Microsoft.Storage --wait` and rerun apply from the same directory so Terraform resumes from its existing state.

## Authorize infrastructure CD

Set the bootstrap `github_oidc_subject` to the exact subject GitHub issues for your repository's `main` branch, in the form `repo:<owner>/<repository>:ref:refs/heads/main`. If the repository uses an immutable subject format, copy it from a workflow run's OIDC token claims. In the local terminal signed in as the Azure owner, register Container Apps, review the bootstrap plan, and apply it.

```sh
az provider register --namespace Microsoft.App --wait
terraform -chdir=infra/azure-bootstrap plan
terraform -chdir=infra/azure-bootstrap apply
```

The infrastructure identity writes Terraform state in `tfstate` and manages the dedicated frontend resource group. Its role delegation is restricted to assigning **Container Apps Contributor** to the separate frontend delivery identity. The bootstrap resource group keeps the managed identities and the RBAC-enabled Key Vault for the private registry. The identity assigned to the container reads from that vault, and the Azure owner stores the registry token there.

Use `terraform -chdir=infra/azure-bootstrap output github_infrastructure_variables` for the GitHub repository's Actions **Variables**. These identifiers let the workflow connect to the Azure Blob backend with OIDC. Its first run checks state and configuration while the frontend image variables are empty. Terraform uses the checked-in provider versions and records any runner-specific checksum locally on the Linux runner.

## Automatic infrastructure changes

On `main`, a push that changes `infra/azure-bootstrap/**`, `infra/azure-app/**`, or the infrastructure workflow runs the shared Terraform workflow. `infra/azure-app` holds the whole application stack: the Container Apps environment, the frontend and backend apps and the backend storage. It was first named `infra/azure-frontend`, so its remote state key is still `azure-frontend.tfstate`; keep that key, because changing it would point Terraform at empty state and recreate every resource. The workflow validates bootstrap changes before the frontend is configured. A manual run is also available for the first deployment after saving the image variables. Terraform applies its saved plan when the detailed exit code is 2, skips apply on a no-change result, and stops on errors. The frontend app's separate [delivery workflow](AZURE_FRONTEND.md) handles new image versions after the first deployment.

Infrastructure and app releases share a deployment queue so that image updates and Terraform changes run one at a time.

Pull request CI validates the bootstrap and application stacks independently against their pinned provider schemas.

## Enable backend delivery

The Azure owner can opt in with `enable_backend = true` when applying bootstrap. In that configuration the infrastructure identity can assign Container Apps Contributor to the separate backend delivery identity, and Storage Blob Data Contributor to the backend delivery and runtime identities within the existing resource group. Setting `AZURE_BACKEND_IMAGE` adds the backend app and storage to the shared infrastructure workflow. [Backend deployment steps](AZURE_BACKEND.md)

[Terraform state backend for Azure Blob Storage](https://developer.hashicorp.com/terraform/language/backend/azurerm)
