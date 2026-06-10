resource "google_redis_instance" "main" {
  name           = local.name_prefix
  tier           = "BASIC"
  memory_size_gb = 1
  region         = var.region
  redis_version  = "REDIS_7_0"

  authorized_network = google_compute_network.main.id
  connect_mode       = "PRIVATE_SERVICE_ACCESS"
}

output "redis_endpoint" {
  value = "${google_redis_instance.main.host}:6379"
}
