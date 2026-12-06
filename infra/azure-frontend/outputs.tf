output "key_vault_name" {
  value = azurerm_key_vault.frontend.name
}

output "github_actions_variables" {
  value = {
    AZURE_FRONTEND_APP            = try(azurerm_container_app.frontend[0].name, null)
    AZURE_FRONTEND_RESOURCE_GROUP = azurerm_resource_group.frontend.name
    AZURE_FRONTEND_CLIENT_ID      = azurerm_user_assigned_identity.github_deploy.client_id
    AZURE_TENANT_ID               = data.azurerm_client_config.current.tenant_id
    AZURE_SUBSCRIPTION_ID         = var.subscription_id
  }
}

output "frontend_url" {
  value = try("https://${azurerm_container_app.frontend[0].ingress[0].fqdn}/", null)
}
