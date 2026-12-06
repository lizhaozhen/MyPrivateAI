terraform {
  required_version = ">= 1.8.0, < 2.0.0"

  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = "~> 2.14.0"
    }
  }
}

variable "subscription_id" {
  type        = string
  description = "Azure subscription that will hold the Terraform state storage."
}

provider "azapi" {
  subscription_id            = var.subscription_id
  skip_provider_registration = false
}

resource "azapi_resource" "state_group" {
  type      = "Microsoft.Resources/resourceGroups@2024-11-01"
  parent_id = "/subscriptions/${var.subscription_id}"
  name      = "myprivateai-terraform"
  location  = "australiaeast"
}

resource "azapi_resource" "state_account" {
  type      = "Microsoft.Storage/storageAccounts@2025-06-01"
  parent_id = azapi_resource.state_group.id
  name      = "mpaitf${substr(sha256(lower(var.subscription_id)), 0, 12)}"
  location  = azapi_resource.state_group.location

  body = {
    kind = "StorageV2"
    sku  = { name = "Standard_LRS" }
    properties = {
      accessTier                   = "Hot"
      allowBlobPublicAccess        = false
      allowSharedKeyAccess         = false
      defaultToOAuthAuthentication = true
      minimumTlsVersion            = "TLS1_2"
      supportsHttpsTrafficOnly     = true
    }
  }
}

resource "azapi_update_resource" "state_blob_service" {
  type        = "Microsoft.Storage/storageAccounts/blobServices@2025-06-01"
  resource_id = "${azapi_resource.state_account.id}/blobServices/default"

  body = {
    properties = {
      isVersioningEnabled = true
      deleteRetentionPolicy = {
        enabled = true
        days    = 7
      }
    }
  }
}

resource "azapi_resource" "state_container" {
  type      = "Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01"
  parent_id = azapi_update_resource.state_blob_service.resource_id
  name      = "tfstate"

  body = {
    properties = { publicAccess = "None" }
  }
}

output "state_storage" {
  value = {
    resource_group_name  = azapi_resource.state_group.name
    storage_account_name = azapi_resource.state_account.name
    container_name       = azapi_resource.state_container.name
  }
}
