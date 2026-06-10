resource "google_artifact_registry_repository" "deploypulse" {
  location      = var.region
  repository_id = "deploypulse"
  format        = "DOCKER"
}

resource "google_compute_network" "main" {
  name                    = local.name_prefix
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "main" {
  name          = local.name_prefix
  ip_cidr_range = "10.0.0.0/24"
  region        = var.region
  network       = google_compute_network.main.id
}

resource "google_vpc_access_connector" "main" {
  name          = "${local.name_prefix}-conn"
  region        = var.region
  network       = google_compute_network.main.id
  ip_cidr_range = "10.8.0.0/28"
}

resource "google_service_account" "deploypulse" {
  account_id   = local.name_prefix
  display_name = "DeployPulse Service Account"
}

resource "google_project_iam_member" "cloudsql" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.deploypulse.email}"
}

resource "google_monitoring_alert_policy" "high_cpu" {
  display_name = "${local.name_prefix} High CPU"
  combiner     = "OR"

  conditions {
    display_name = "CPU > 80%"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND metric.type=\"run.googleapis.com/container/cpu/utilization\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      duration        = "60s"
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
}
