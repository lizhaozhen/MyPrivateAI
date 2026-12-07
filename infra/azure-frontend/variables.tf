variable "subscription_id" {
  type        = string
  description = "Azure subscription where the frontend is hosted."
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

variable "backend_image" {
  type        = string
  default     = null
  description = "Initial private backend GHCR image by digest."

  validation {
    condition = var.backend_image == null ? true : can(regex(
      "^ghcr\\.io/[a-z0-9._/-]+@sha256:[a-f0-9]{64}$", var.backend_image
    ))
    error_message = "Specify a GHCR image reference ending in @sha256:<64 lowercase hex digits>."
  }
}

variable "backend_model_enabled" {
  type        = bool
  default     = false
  description = "Load the optional llm-api-key secret from the backend vault."
}


variable "backend_llm_model" {
  type        = string
  default     = ""
  description = "OpenAI model ID for analysis and answers. An empty value uses the backend image default."
}

variable "backend_embedding_model" {
  type        = string
  default     = ""
  description = "OpenAI embedding model ID for indexing and search. An empty value uses the backend image default."
}

variable "backend_public_origin" {
  type        = string
  default     = ""
  description = "Browser-facing HTTPS origin. Empty uses the frontend Container App's public domain."
}

variable "backend_oidc_discovery_url" {
  type        = string
  default     = ""
  description = "HTTPS OpenID Provider discovery URL. Set with backend_oidc_client_id."
}

variable "backend_oidc_client_id" {
  type        = string
  default     = ""
  description = "Public OIDC client ID. The client and state secrets come from the backend Key Vault."
}
