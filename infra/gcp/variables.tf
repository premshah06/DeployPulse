variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "production"
}

variable "image_tag" {
  description = "Docker image tag (git SHA)"
  type        = string
  default     = "latest"
}

variable "db_password" {
  description = "PostgreSQL password"
  type        = string
  sensitive   = true
}

locals {
  name_prefix = "deploypulse-${var.environment}"
  api_image   = "us-docker.pkg.dev/${var.project_id}/deploypulse/api:${var.image_tag}"
}
