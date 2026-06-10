resource "google_cloud_run_v2_service" "api" {
  name     = "${local.name_prefix}-api"
  location = var.region

  template {
    scaling {
      min_instance_count = 1
      max_instance_count = 10
    }

    service_account = google_service_account.deploypulse.email

    vpc_access {
      connector = google_vpc_access_connector.main.id
      egress    = "PRIVATE_RANGES_ONLY"
    }

    containers {
      image = local.api_image

      ports {
        container_port = 8000
      }

      env {
        name  = "DATABASE_URL"
        value = "postgresql+asyncpg://deploypulse:${var.db_password}@/deploypulse?host=/cloudsql/${var.project_id}:${var.region}:${local.name_prefix}"
      }

      env {
        name  = "REDIS_URL"
        value = "redis://${google_redis_instance.main.host}:6379/0"
      }

      env {
        name  = "ENVIRONMENT"
        value = var.environment
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
      }
    }
  }
}

resource "google_cloud_run_v2_service" "processor" {
  name     = "${local.name_prefix}-processor"
  location = var.region

  template {
    scaling {
      min_instance_count = 1
      max_instance_count = 3
    }

    service_account = google_service_account.deploypulse.email

    vpc_access {
      connector = google_vpc_access_connector.main.id
      egress    = "PRIVATE_RANGES_ONLY"
    }

    containers {
      image   = local.api_image
      command = ["python", "-m", "backend.processor.consumer"]

      env {
        name  = "DATABASE_URL"
        value = "postgresql+asyncpg://deploypulse:${var.db_password}@/deploypulse?host=/cloudsql/${var.project_id}:${var.region}:${local.name_prefix}"
      }

      env {
        name  = "REDIS_URL"
        value = "redis://${google_redis_instance.main.host}:6379/0"
      }
    }
  }
}

# Allow unauthenticated access to API
resource "google_cloud_run_service_iam_member" "api_public" {
  location = var.region
  service  = google_cloud_run_v2_service.api.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}

output "cloud_run_url" {
  value = google_cloud_run_v2_service.api.uri
}
