locals {
  bootstrap_group = "myprivateai-terraform"
  key_vault_name  = "myprivateai-kv-${substr(sha256(lower(var.subscription_id)), 0, 8)}"
  name_prefix     = "myprivateai"
}

data "azurerm_resource_group" "frontend" {
  name = "${local.name_prefix}-frontend"
}

data "azurerm_user_assigned_identity" "registry_pull" {
  name                = "${local.name_prefix}-frontend-pull"
  resource_group_name = local.bootstrap_group
}

data "azurerm_user_assigned_identity" "github_deploy" {
  name                = "${local.name_prefix}-frontend-deploy"
  resource_group_name = local.bootstrap_group
}

resource "azurerm_container_app_environment" "frontend" {
  name                = "${local.name_prefix}-apps"
  location            = data.azurerm_resource_group.frontend.location
  resource_group_name = data.azurerm_resource_group.frontend.name

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}
