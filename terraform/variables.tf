variable "project_id" {
  description = "GCP project ID (from console.cloud.google.com)."
  type        = string
}

variable "region" {
  description = "Region for Cloud Run and Artifact Registry."
  type        = string
  default     = "us-central1"
}

variable "name" {
  description = "Prefix for every resource this config creates."
  type        = string
  default     = "resume-desk"
}

variable "image" {
  description = "Full image URL to run, e.g. us-central1-docker.pkg.dev/PROJECT/resume-desk-repo/resume-desk:v1. Leave empty on the first apply (see README)."
  type        = string
  default     = ""
}

variable "llm_provider" {
  description = "Model provider the backend uses: openai or anthropic."
  type        = string
  default     = "openai"

  validation {
    condition     = contains(["anthropic", "openai"], var.llm_provider)
    error_message = "llm_provider must be \"anthropic\" or \"openai\"."
  }
}

variable "openai_model" {
  description = "OpenAI model for the Balanced and Most capable settings."
  type        = string
  default     = "gpt-5.5"
}

variable "openai_model_quick" {
  description = "OpenAI model for the Fast setting."
  type        = string
  default     = "gpt-5.4-mini"
}

variable "access_code" {
  description = "Optional code users must enter before the AI features work. Empty means open to anyone with the URL."
  type        = string
  default     = ""
  sensitive   = true
}

variable "public" {
  description = "Allow unauthenticated access to the Cloud Run URL."
  type        = bool
  default     = true
}

variable "max_instances" {
  description = "Upper bound on Cloud Run instances (keeps cost predictable)."
  type        = number
  default     = 2
}
