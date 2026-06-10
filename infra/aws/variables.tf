variable "environment" {
  description = "Deployment environment (production, staging)"
  type        = string
  default     = "production"
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "image_tag" {
  description = "Docker image tag (git SHA)"
  type        = string
  default     = "latest"
}

variable "db_password" {
  description = "PostgreSQL master password"
  type        = string
  sensitive   = true
}

variable "deploy_to_existing_vpc" {
  description = "Use existing VPC instead of creating one"
  type        = bool
  default     = false
}

variable "existing_vpc_id" {
  description = "Existing VPC ID (only used when deploy_to_existing_vpc = true)"
  type        = string
  default     = ""
}

locals {
  name_prefix = "deploypulse-${var.environment}"
  common_tags = {
    Project     = "deploypulse"
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}
