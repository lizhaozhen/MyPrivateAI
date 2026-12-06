data "azapi_client_config" "owner" {}

locals {
  frontend_deployment_role = "358470bc-b998-42bd-ab17-a7e34c199c0f"
  app_deploy_principals = var.github_oidc_subject == null ? [] : concat(
    [azapi_resource.frontend_identity["deploy"].output.principal_id],
    local.backend_enabled ? [azapi_resource.backend_identity["deploy"].output.principal_id] : [],
  )
  blob_principals = [
    for identity in azapi_resource.backend_identity : identity.output.principal_id
  ]
  role_delegations = concat(
    [{ role = local.frontend_deployment_role, principals = local.app_deploy_principals }],
    local.backend_enabled ? [{ role = local.blob_data_role, principals = local.blob_principals }] : [],
  )
  frontend_role_condition = var.github_oidc_subject == null ? null : join(" AND ", [
    for operation, attribute in { write = "Request", delete = "Resource" } : format(
      "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/%s'})) OR (%s))",
      operation,
      join(" OR ", [for delegation in local.role_delegations : format(
        "(@%s[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {%s} AND @%s[Microsoft.Authorization/roleAssignments:PrincipalId] ForAnyOfAnyValues:GuidEquals {%s})",
        attribute, delegation.role, attribute, join(", ", delegation.principals),
      )]),
    )
  ])

  frontend_permissions = {
    infrastructure = {
      scope     = azapi_resource.frontend_group[0].id
      principal = azapi_resource.github_infrastructure[0].output.principal_id
      role      = "b24988ac-6180-42a0-ab88-20f7382dd24c"
    }
    frontend_role = {
      scope     = azapi_resource.frontend_group[0].id
      principal = azapi_resource.github_infrastructure[0].output.principal_id
      role      = "f58310d9-a9f6-439a-9e8d-f62e7b41a168"
      condition = local.frontend_role_condition
    }
    attach_registry_identity = {
      scope     = azapi_resource.frontend_identity["pull"].id
      principal = azapi_resource.github_infrastructure[0].output.principal_id
      role      = "f1a07417-d97a-45cb-824c-7a7467783830"
    }
    read_frontend_identity = {
      scope     = azapi_resource.frontend_identity["deploy"].id
      principal = azapi_resource.github_infrastructure[0].output.principal_id
      role      = "acdd72a7-3385-48ef-bd42-f606fba81ae7"
    }
    frontend_vault_operator = {
      scope          = azapi_resource.frontend_vault[0].id
      principal      = data.azapi_client_config.owner.object_id
      principal_type = "User"
      role           = "b86a8fe4-44ce-4948-aee5-eccb2c155cd7"
    }
    frontend_vault_reader = {
      scope     = azapi_resource.frontend_vault[0].id
      principal = azapi_resource.frontend_identity["pull"].output.principal_id
      role      = "4633458b-17de-408a-b874-0445c86b69e6"
    }
  }
}

resource "azapi_resource" "frontend_group" {
  count = var.github_oidc_subject == null ? 0 : 1

  type      = "Microsoft.Resources/resourceGroups@2024-11-01"
  parent_id = "/subscriptions/${var.subscription_id}"
  name      = "myprivateai-frontend"
  location  = azapi_resource.state_group.location
}

resource "azapi_resource" "frontend_vault" {
  count = var.github_oidc_subject == null ? 0 : 1

  type      = "Microsoft.KeyVault/vaults@2025-05-01"
  parent_id = azapi_resource.state_group.id
  name      = "myprivateai-kv-${substr(sha256(lower(var.subscription_id)), 0, 8)}"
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

resource "azapi_resource" "frontend_identity" {
  for_each = var.github_oidc_subject == null ? toset([]) : toset(["deploy", "pull"])

  type      = "Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30"
  parent_id = azapi_resource.state_group.id
  name      = "myprivateai-frontend-${each.key}"
  location  = azapi_resource.state_group.location

  response_export_values = {
    client_id    = "properties.clientId"
    principal_id = "properties.principalId"
  }
}

resource "azapi_resource" "frontend_deployment_oidc" {
  count = var.github_oidc_subject == null ? 0 : 1

  type      = "Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2024-11-30"
  parent_id = azapi_resource.frontend_identity["deploy"].id
  name      = "github-main"

  body = {
    properties = {
      audiences = ["api://AzureADTokenExchange"]
      issuer    = "https://token.actions.githubusercontent.com"
      subject   = var.github_oidc_subject
    }
  }
}

resource "azapi_resource" "frontend_permissions" {
  for_each = var.github_oidc_subject == null ? toset([]) : toset(keys(local.frontend_permissions))

  type      = "Microsoft.Authorization/roleAssignments@2022-04-01"
  parent_id = local.frontend_permissions[each.key].scope
  name      = uuidv5("url", "${local.frontend_permissions[each.key].scope}/${local.frontend_permissions[each.key].principal}/${local.frontend_permissions[each.key].role}")

  body = {
    properties = merge({
      principalId      = local.frontend_permissions[each.key].principal
      principalType    = try(local.frontend_permissions[each.key].principal_type, "ServicePrincipal")
      roleDefinitionId = "/subscriptions/${var.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${local.frontend_permissions[each.key].role}"
      }, try(local.frontend_permissions[each.key].condition, null) == null ? {} : {
      condition        = local.frontend_permissions[each.key].condition
      conditionVersion = "2.0"
    })
  }
}

output "frontend_key_vault_name" {
  value = one(azapi_resource.frontend_vault[*].name)
}

