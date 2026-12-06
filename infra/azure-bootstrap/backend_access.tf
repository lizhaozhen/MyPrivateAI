variable "enable_backend" {
  type        = bool
  default     = false
  description = "Create the backend deployment and runtime identities and their Key Vault."
}

locals {
  backend_enabled = var.enable_backend && var.github_oidc_subject != null
  backend_vault   = "mpai-backend-kv-${substr(sha256(lower(var.subscription_id)), 0, 8)}"
  blob_data_role  = "ba92f5b4-2d11-453d-a403-e96b0029c9fe"
  backend_permissions = {
    attach_backend_identity = {
      scope     = azapi_resource.backend_identity["runtime"].id
      principal = azapi_resource.github_infrastructure[0].output.principal_id
      role      = "f1a07417-d97a-45cb-824c-7a7467783830"
    }
    read_backend_identity = {
      scope     = azapi_resource.backend_identity["deploy"].id
      principal = azapi_resource.github_infrastructure[0].output.principal_id
      role      = "acdd72a7-3385-48ef-bd42-f606fba81ae7"
    }
    backend_vault_operator = {
      scope          = azapi_resource.backend_vault[0].id
      principal      = data.azapi_client_config.owner.object_id
      principal_type = "User"
      role           = "b86a8fe4-44ce-4948-aee5-eccb2c155cd7"
    }
    backend_vault_reader = {
      scope     = azapi_resource.backend_vault[0].id
      principal = azapi_resource.backend_identity["runtime"].output.principal_id
      role      = "4633458b-17de-408a-b874-0445c86b69e6"
    }
  }
}

resource "azapi_resource" "backend_identity" {
  for_each = local.backend_enabled ? toset(["deploy", "runtime"]) : toset([])

  type      = "Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30"
  parent_id = azapi_resource.state_group.id
  name      = "myprivateai-backend-${each.key}"
  location  = azapi_resource.state_group.location

  response_export_values = {
    client_id    = "properties.clientId"
    principal_id = "properties.principalId"
  }
}

resource "azapi_resource" "backend_deployment_oidc" {
  count = local.backend_enabled ? 1 : 0

  type      = "Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2024-11-30"
  parent_id = azapi_resource.backend_identity["deploy"].id
  name      = "github-main"

  body = {
    properties = {
      audiences = ["api://AzureADTokenExchange"]
      issuer    = "https://token.actions.githubusercontent.com"
      subject   = var.github_oidc_subject
    }
  }
}

resource "azapi_resource" "backend_vault" {
  count = local.backend_enabled ? 1 : 0

  type      = "Microsoft.KeyVault/vaults@2025-05-01"
  parent_id = azapi_resource.state_group.id
  name      = local.backend_vault
  location  = azapi_resource.state_group.location

  body = {
    properties = {
      accessPolicies          = []
      tenantId                = data.azapi_client_config.owner.tenant_id
      sku                     = { family = "A", name = "standard" }
      enableRbacAuthorization = true
    }
  }
}

resource "azapi_resource" "backend_permissions" {
  for_each = local.backend_enabled ? toset(keys(local.backend_permissions)) : toset([])

  type      = "Microsoft.Authorization/roleAssignments@2022-04-01"
  parent_id = local.backend_permissions[each.key].scope
  name      = uuidv5("url", "${local.backend_permissions[each.key].scope}/${local.backend_permissions[each.key].principal}/${local.backend_permissions[each.key].role}")

  body = {
    properties = {
      principalId      = local.backend_permissions[each.key].principal
      principalType    = try(local.backend_permissions[each.key].principal_type, "ServicePrincipal")
      roleDefinitionId = "/subscriptions/${var.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${local.backend_permissions[each.key].role}"
    }
  }
}

output "backend_key_vault_name" {
  value = try(azapi_resource.backend_vault[0].name, null)
}
