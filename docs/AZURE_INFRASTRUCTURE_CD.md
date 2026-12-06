# Azure infrastructure CD

[简体中文](AZURE_INFRASTRUCTURE_CD.zh-CN.md)

## Preview the Terraform state storage

`infra/azure-bootstrap` defines the storage that will hold Terraform state for the infrastructure workflow. It uses a dedicated resource group in Australia East and a private `tfstate` container in Standard locally redundant Blob Storage. Shared Key and anonymous blob access are disabled. Blob versioning is enabled, and deleted blobs are retained for seven days. AzAPI manages these resources through Azure Resource Manager without retrieving storage keys.

In the local terminal that is signed in to Azure, run:

```sh
terraform -chdir=infra/azure-bootstrap init
terraform -chdir=infra/azure-bootstrap plan
```

The bootstrap stack reads the subscription ID from its ignored `terraform.tfvars`. In a new checkout, create this file with the `subscription_id` of the intended subscription. The initial preview shows four additions: a resource group, a storage account, Blob service settings, and a container. Keep bootstrap state outside version control.

During apply, AzAPI can register `Microsoft.Storage` on a new subscription. If Azure still reports `MissingSubscriptionRegistration`, wait for registration with `az provider register --namespace Microsoft.Storage --wait` and rerun apply from the same directory so Terraform resumes from its existing state.

## Preview GitHub Actions access to state

Once the state storage exists, set `github_oidc_subject` in the bootstrap `terraform.tfvars` to the repository's verified `main`-branch subject from the [frontend deployment guide](AZURE_FRONTEND.md#first-deployment). Run `terraform -chdir=infra/azure-bootstrap plan` again. The plan adds a managed identity, a GitHub federated credential, and a **Storage Blob Data Contributor** assignment at the `tfstate` container scope.

The `github_infrastructure_variables` output supplies the identifiers for the infrastructure workflow. Access to deploy workload resources is configured separately. Frontend image delivery uses the separate [frontend workflow](AZURE_FRONTEND.md).

[Terraform state backend for Azure Blob Storage](https://developer.hashicorp.com/terraform/language/backend/azurerm)
