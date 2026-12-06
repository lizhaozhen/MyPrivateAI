variable "subscription_id" {
  type        = string
  description = "Azure subscription where the frontend is hosted."
}

variable "name_prefix" {
  type        = string
  default     = "myprivateai"
  description = "Prefix for the resource group, app, environment, and identities."

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,17}$", var.name_prefix))
    error_message = "Use 2 to 18 lowercase letters or digits, starting with a letter."
  }
}

variable "location" {
  type        = string
  default     = "australiaeast"
  description = "Azure region."
}

variable "key_vault_name" {
  type        = string
  description = "Globally unique Azure Key Vault name."
}

variable "github_oidc_subject" {
  type        = string
  description = "Exact GitHub Actions OIDC subject for the repository's main branch."

  validation {
    condition     = can(regex("^repo:[^/:]+/[^/:]+:ref:refs/heads/main$", var.github_oidc_subject))
    error_message = "Enter the exact GitHub Actions OIDC subject for refs/heads/main."
  }
}

variable "frontend_image" {
  type        = string
  default     = null
  description = "Initial private GHCR image by digest, copied from the workflow summary."

  validation {
    condition = var.frontend_image == null ? true : can(regex(
      "^ghcr\\.io/[a-z0-9._/-]+@sha256:[a-f0-9]{64}$", var.frontend_image
    ))
    error_message = "Specify a GHCR image reference ending in @sha256:<64 lowercase hex digits>."
  }
}

variable "ghcr_username" {
  type        = string
  default     = null
  description = "GitHub account that owns the private package read token in Key Vault."
}

variable "backend_origin" {
  type        = string
  default     = null
  description = "Optional FastAPI origin. Leave unset for the frontend-only deployment."
}
