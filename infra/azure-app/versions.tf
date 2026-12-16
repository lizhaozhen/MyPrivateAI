terraform {
  required_version = ">= 1.8.0, < 2.0.0"

  backend "azurerm" {
    # The stack was first created as infra/azure-frontend and now manages the whole app.
    # Keep this key: changing it points Terraform at empty state and recreates every resource.
    key              = "azure-frontend.tfstate"
    use_oidc         = true
    use_azuread_auth = true
  }

  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = "~> 2.14.0"
    }

    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.66.0"
    }
  }
}

provider "azurerm" {
  features {}

  subscription_id                 = var.subscription_id
  resource_provider_registrations = "none"
}

provider "azapi" {
  subscription_id            = var.subscription_id
  skip_provider_registration = true
}
