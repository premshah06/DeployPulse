resource "google_sql_database_instance" "postgres" {
  name             = local.name_prefix
  database_version = "POSTGRES_15"
  region           = var.region

  settings {
    tier = "db-f1-micro"

    backup_configuration {
      enabled    = true
      start_time = "03:00"
    }

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.main.id
    }
  }

  deletion_protection = var.environment == "production"
}

resource "google_sql_database" "deploypulse" {
  name     = "deploypulse"
  instance = google_sql_database_instance.postgres.name
}

resource "google_sql_user" "deploypulse" {
  name     = "deploypulse"
  instance = google_sql_database_instance.postgres.name
  password = var.db_password
}

output "rds_endpoint" {
  value = google_sql_database_instance.postgres.private_ip_address
}
