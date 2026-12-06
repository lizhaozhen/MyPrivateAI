data "azurerm_client_config" "current" {}

resource "azurerm_resource_group" "frontend" {
  name     = "${var.name_prefix}-frontend"
  location = var.location
}

resource "azurerm_container_app_environment" "frontend" {
  name                = "${var.name_prefix}-apps"
  location            = azurerm_resource_group.frontend.location
  resource_group_name = azurerm_resource_group.frontend.name

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}

resource "azurerm_key_vault" "frontend" {
  name                       = var.key_vault_name
  location                   = azurerm_resource_group.frontend.location
  resource_group_name        = azurerm_resource_group.frontend.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
}

resource "azurerm_role_assignment" "key_vault_setup" {
  scope                = azurerm_key_vault.frontend.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.current.object_id
}

resource "azurerm_user_assigned_identity" "registry_pull" {
  name                = "${var.name_prefix}-frontend-pull"
  location            = azurerm_resource_group.frontend.location
  resource_group_name = azurerm_resource_group.frontend.name
}

resource "azurerm_role_assignment" "registry_pull" {
  scope                = azurerm_key_vault.frontend.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.registry_pull.principal_id
  principal_type      = "ServicePrincipal"
}

resource "azurerm_user_assigned_identity" "github_deploy" {
  name                = "${var.name_prefix}-frontend-deploy"
  location            = azurerm_resource_group.frontend.location
  resource_group_name = azurerm_resource_group.frontend.name
}

resource "azurerm_federated_identity_credential" "github_main" {
  name                      = "github-main"
  user_assigned_identity_id = azurerm_user_assigned_identity.github_deploy.id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = "https://token.actions.githubusercontent.com"
  subject                   = var.github_oidc_subject
}
