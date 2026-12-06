locals {
  backend_enabled       = var.backend_image != null
  backend_storage_name  = "mpaidata${substr(sha256(lower(var.subscription_id)), 0, 12)}"
  backend_container_ids = { for key, container in azapi_resource.backend_container : key => container.id }
}

resource "azapi_resource" "backend_storage" {
  count = local.backend_enabled ? 1 : 0

  type      = "Microsoft.Storage/storageAccounts@2025-06-01"
  parent_id = data.azurerm_resource_group.frontend.id
  name      = local.backend_storage_name
  location  = data.azurerm_resource_group.frontend.location
  body = {
    kind = "StorageV2"
    sku  = { name = "Standard_LRS" }
    properties = {
      allowBlobPublicAccess        = false
      allowSharedKeyAccess         = false
      defaultToOAuthAuthentication = true
      minimumTlsVersion            = "TLS1_2"
      supportsHttpsTrafficOnly     = true
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "azapi_resource" "backend_container" {
  for_each = local.backend_enabled ? toset(["documents", "build-sources"]) : toset([])

  type      = "Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01"
  parent_id = "${azapi_resource.backend_storage[0].id}/blobServices/default"
  name      = each.key
  body = {
    properties = { publicAccess = "None" }
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "azurerm_role_assignment" "backend_blob" {
  for_each = local.backend_container_ids

  scope                = each.value
  role_definition_name = "Storage Blob Data Contributor"
  principal_type       = "ServicePrincipal"
  principal_id         = each.key == "documents" ? data.azurerm_user_assigned_identity.backend_runtime[0].principal_id : data.azurerm_user_assigned_identity.backend_deploy[0].principal_id
}
