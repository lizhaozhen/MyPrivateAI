resource "azurerm_container_app" "frontend" {
  count = var.frontend_image == null ? 0 : 1

  name                         = "${var.name_prefix}-frontend"
  resource_group_name          = azurerm_resource_group.frontend.name
  container_app_environment_id = azurerm_container_app_environment.frontend.id
  workload_profile_name        = "Consumption"
  revision_mode                = "Single"
  max_inactive_revisions       = 3

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.registry_pull.id]
  }

  secret {
    name                = "ghcr-pull-token"
    key_vault_secret_id = "${azurerm_key_vault.frontend.vault_uri}secrets/ghcr-pull-token"
    identity            = azurerm_user_assigned_identity.registry_pull.id
  }

  registry {
    server               = "ghcr.io"
    username             = var.ghcr_username
    password_secret_name = "ghcr-pull-token"
  }

  template {
    min_replicas = 0
    max_replicas = 1

    container {
      name   = "frontend"
      image  = var.frontend_image
      cpu    = 0.25
      memory = "0.5Gi"

      dynamic "env" {
        for_each = var.backend_origin == null ? [] : [var.backend_origin]
        content {
          name  = "MYPRIVATEAI_API_PROXY_TARGET"
          value = env.value
        }
      }
    }
  }

  ingress {
    external_enabled           = true
    target_port                = 8080
    allow_insecure_connections = false
    transport                  = "http"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  lifecycle {
    ignore_changes = [template[0].container[0].image]

    precondition {
      condition     = var.ghcr_username != null
      error_message = "Set ghcr_username when you set frontend_image."
    }
  }

  depends_on = [azurerm_role_assignment.registry_pull]
}

resource "azurerm_role_assignment" "github_deploy" {
  count = var.frontend_image == null ? 0 : 1

  scope                = azurerm_container_app.frontend[0].id
  role_definition_name = "Container Apps Contributor"
  principal_id         = azurerm_user_assigned_identity.github_deploy.principal_id
  principal_type      = "ServicePrincipal"
}
