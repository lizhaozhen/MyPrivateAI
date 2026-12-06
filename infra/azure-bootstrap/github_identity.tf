variable "github_oidc_subject" {
  type        = string
  default     = null
  description = "Exact GitHub Actions OIDC subject for the repository's main branch."

  validation {
    condition     = var.github_oidc_subject == null ? true : can(regex("^repo:[^/:]+/[^/:]+:ref:refs/heads/main$", var.github_oidc_subject))
    error_message = "Enter the exact GitHub Actions OIDC subject for refs/heads/main."
  }
}

resource "azapi_resource" "github_infrastructure" {
  count = var.github_oidc_subject == null ? 0 : 1

  type      = "Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30"
  parent_id = azapi_resource.state_group.id
  name      = "myprivateai-github-infrastructure"
  location  = azapi_resource.state_group.location

  response_export_values = {
    client_id    = "properties.clientId"
    principal_id = "properties.principalId"
    tenant_id    = "properties.tenantId"
  }
}

resource "azapi_resource" "github_infrastructure_oidc" {
  count = var.github_oidc_subject == null ? 0 : 1

  type      = "Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2024-11-30"
  parent_id = azapi_resource.github_infrastructure[count.index].id
  name      = "github-main"

  body = {
    properties = {
      audiences = ["api://AzureADTokenExchange"]
      issuer    = "https://token.actions.githubusercontent.com"
      subject   = var.github_oidc_subject
    }
  }
}

resource "azapi_resource" "github_state_access" {
  count = var.github_oidc_subject == null ? 0 : 1

  type      = "Microsoft.Authorization/roleAssignments@2022-04-01"
  parent_id = azapi_resource.state_container.id
  name      = uuidv5("url", "${azapi_resource.state_container.id}/${azapi_resource.github_infrastructure[count.index].output.principal_id}/storage-blob-data-contributor")

  body = {
    properties = {
      principalId      = azapi_resource.github_infrastructure[count.index].output.principal_id
      principalType    = "ServicePrincipal"
      roleDefinitionId = "/subscriptions/${var.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/ba92f5b4-2d11-453d-a403-e96b0029c9fe"
    }
  }
}

output "github_infrastructure_variables" {
  value = var.github_oidc_subject == null ? null : {
    AZURE_INFRA_CLIENT_ID         = azapi_resource.github_infrastructure[0].output.client_id
    AZURE_TENANT_ID               = azapi_resource.github_infrastructure[0].output.tenant_id
    AZURE_SUBSCRIPTION_ID         = var.subscription_id
    AZURE_TFSTATE_STORAGE_ACCOUNT = azapi_resource.state_account.name
    AZURE_TFSTATE_CONTAINER       = azapi_resource.state_container.name
  }
}
