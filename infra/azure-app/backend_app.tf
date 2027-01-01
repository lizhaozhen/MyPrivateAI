locals {
  backend_vault_url = "https://mpai-backend-kv-${substr(sha256(lower(var.subscription_id)), 0, 8)}.vault.azure.net"
  frontend_public_origin = var.backend_public_origin != "" ? var.backend_public_origin : try(
    "https://${azurerm_container_app.frontend[0].ingress[0].fqdn}", ""
  )
  backend_env = merge({
    MYPRIVATEAI_LLM_PROVIDER       = "openai"
    MYPRIVATEAI_EMBEDDING_PROVIDER = "openai"
    MYPRIVATEAI_PUBLIC_ORIGIN      = local.frontend_public_origin
    MYPRIVATEAI_PDF_STORAGE        = "azure"
    MYPRIVATEAI_BLOB_ACCOUNT_URL   = "https://${local.backend_storage_name}.blob.core.windows.net"
    MYPRIVATEAI_BLOB_CONTAINER     = "documents"
    AZURE_CLIENT_ID                = try(data.azurerm_user_assigned_identity.backend_runtime[0].client_id, "")
    }, {
    for name, model in {
      MYPRIVATEAI_LLM_MODEL       = var.backend_llm_model
      MYPRIVATEAI_EMBEDDING_MODEL = var.backend_embedding_model
    } : name => trimspace(model) if trimspace(model) != ""
    }, var.backend_oidc_client_id != "" ? {
    MYPRIVATEAI_OIDC_CLIENT_ID     = var.backend_oidc_client_id
    MYPRIVATEAI_OIDC_DISCOVERY_URL = var.backend_oidc_discovery_url
  } : {})
  backend_secrets = merge({
    MYPRIVATEAI_DATABASE_URL = "database-url"
    }, var.backend_model_enabled ? {
    MYPRIVATEAI_LLM_API_KEY = "llm-api-key"
    } : {}, var.backend_oidc_client_id != "" ? {
    MYPRIVATEAI_OIDC_CLIENT_SECRET = "oidc-client-secret"
    MYPRIVATEAI_OIDC_STATE_SECRET  = "oidc-state-secret"
  } : {})
}

data "azurerm_user_assigned_identity" "backend_runtime" {
  count = local.backend_enabled ? 1 : 0

  name                = "${local.name_prefix}-backend-runtime"
  resource_group_name = local.bootstrap_group
}

data "azurerm_user_assigned_identity" "backend_deploy" {
  count = local.backend_enabled ? 1 : 0

  name                = "${local.name_prefix}-backend-deploy"
  resource_group_name = local.bootstrap_group
}

resource "azurerm_container_app" "backend" {
  count = local.backend_enabled ? 1 : 0

  name                         = "${local.name_prefix}-backend"
  resource_group_name          = data.azurerm_resource_group.frontend.name
  container_app_environment_id = azurerm_container_app_environment.frontend.id
  workload_profile_name        = "Consumption"
  revision_mode                = "Single"
  max_inactive_revisions       = 3

  identity {
    type         = "UserAssigned"
    identity_ids = [data.azurerm_user_assigned_identity.backend_runtime[0].id]
  }

  dynamic "secret" {
    for_each = toset(concat(["ghcr-pull-token"], values(local.backend_secrets)))
    content {
      name                = secret.key
      key_vault_secret_id = "${local.backend_vault_url}/secrets/${secret.key}"
      identity            = data.azurerm_user_assigned_identity.backend_runtime[0].id
    }
  }

  registry {
    server               = "ghcr.io"
    username             = var.ghcr_username
    password_secret_name = "ghcr-pull-token"
  }

  template {
    # Idle replicas are billed around the clock, so stop the backend when nobody uses it.
    min_replicas = 0
    max_replicas = 1

    container {
      name   = "backend"
      image  = var.backend_image
      cpu    = 0.5
      memory = "1Gi"

      dynamic "env" {
        for_each = local.backend_env
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = local.backend_secrets
        content {
          name        = env.key
          secret_name = env.value
        }
      }

      readiness_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/api/ready"
        interval_seconds        = 10
        timeout                 = 10
        failure_count_threshold = 12
        # The default of 3 would add about 20 seconds to every cold start.
        success_count_threshold = 1
      }
    }
  }

  ingress {
    external_enabled           = false
    target_port                = 8000
    allow_insecure_connections = false
    transport                  = "http"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  depends_on = [azurerm_role_assignment.backend_blob]

  lifecycle {
    ignore_changes = [template[0].container[0].image]

    precondition {
      condition     = local.frontend_public_origin != ""
      error_message = "Provide backend_public_origin when deploying a backend without the frontend resource."
    }

    precondition {
      condition     = (var.backend_oidc_discovery_url == "") == (var.backend_oidc_client_id == "")
      error_message = "Set both backend_oidc_discovery_url and backend_oidc_client_id to enable OIDC."
    }

    precondition {
      condition     = var.ghcr_username != null
      error_message = "Set ghcr_username when you set backend_image."
    }
  }
}

resource "azurerm_role_assignment" "backend_deploy" {
  count = local.backend_enabled ? 1 : 0

  scope                = azurerm_container_app.backend[0].id
  role_definition_name = "Container Apps Contributor"
  principal_id         = data.azurerm_user_assigned_identity.backend_deploy[0].principal_id
  principal_type       = "ServicePrincipal"
}

output "backend_actions_variables" {
  value = local.backend_enabled ? {
    AZURE_BACKEND_APP             = azurerm_container_app.backend[0].name
    AZURE_BACKEND_RESOURCE_GROUP  = data.azurerm_resource_group.frontend.name
    AZURE_BACKEND_CLIENT_ID       = data.azurerm_user_assigned_identity.backend_deploy[0].client_id
    AZURE_BACKEND_STORAGE_ACCOUNT = azapi_resource.backend_storage[0].name
  } : null
}

output "backend_internal_origin" {
  value = try("https://${azurerm_container_app.backend[0].ingress[0].fqdn}", null)
}
