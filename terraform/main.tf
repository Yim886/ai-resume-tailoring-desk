# Resume Tailoring Desk on Google Cloud:
#   Artifact Registry (Docker images) -> Cloud Run (the app, scale to zero)
#   Secret Manager holds the LLM API key; a dedicated service account reads it.
#
# Two-step apply (see README):
#   1. terraform apply -var image=""        creates registry + secret container (no Cloud Run yet)
#   2. add the key to the secret, push the image, then terraform apply -var image=<url>

locals {
  services = [
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "iam.googleapis.com",
  ]
  key_env = var.llm_provider == "openai" ? "OPENAI_API_KEY" : "ANTHROPIC_API_KEY"
  deploy  = var.image != ""
}

resource "google_project_service" "services" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}

# ---- container registry ----
resource "google_artifact_registry_repository" "repo" {
  location      = var.region
  repository_id = "${var.name}-repo"
  format        = "DOCKER"
  description   = "Images for the Resume Tailoring Desk"

  # Keep the registry small: only the 5 newest images are kept.
  cleanup_policies {
    id     = "keep-recent"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }

  depends_on = [google_project_service.services]
}

# ---- API key secret (the value is added with gcloud, so it never appears in Terraform state) ----
resource "google_secret_manager_secret" "llm_key" {
  secret_id = "${var.name}-llm-api-key"
  replication {
    auto {}
  }
  depends_on = [google_project_service.services]
}

# ---- runtime identity: can read the key, nothing else ----
resource "google_service_account" "run" {
  account_id   = "${var.name}-run"
  display_name = "Resume Tailoring Desk (Cloud Run)"
  depends_on   = [google_project_service.services]
}

resource "google_secret_manager_secret_iam_member" "run_reads_key" {
  secret_id = google_secret_manager_secret.llm_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.run.email}"
}

# ---- the app ----
resource "google_cloud_run_v2_service" "app" {
  count               = local.deploy ? 1 : 0
  name                = var.name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.run.email
    timeout         = "900s" # long resumes at "Most capable" can take several minutes

    scaling {
      min_instance_count = 0 # scale to zero: no cost when nobody is using it
      max_instance_count = var.max_instances
    }

    containers {
      image = var.image

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
        cpu_idle = true
      }

      env {
        name  = "LLM_PROVIDER"
        value = var.llm_provider
      }

      env {
        name = local.key_env
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.llm_key.secret_id
            version = "latest"
          }
        }
      }

      env {
        name  = "OPENAI_MODEL"
        value = var.openai_model
      }

      env {
        name  = "OPENAI_MODEL_QUICK"
        value = var.openai_model_quick
      }

      # Only add ACCESS_CODE when one is set. The code itself is sensitive, so the
      # loop runs on the (non-secret) yes/no answer and the value is read inside.
      dynamic "env" {
        for_each = nonsensitive(var.access_code != "") ? ["ACCESS_CODE"] : []
        content {
          name  = env.value
          value = var.access_code
        }
      }

      startup_probe {
        http_get {
          path = "/healthz"
        }
        period_seconds    = 3
        failure_threshold = 10
      }

      liveness_probe {
        http_get {
          path = "/healthz"
        }
        period_seconds = 30
      }
    }
  }

  depends_on = [google_secret_manager_secret_iam_member.run_reads_key]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = local.deploy && var.public ? 1 : 0
  project  = google_cloud_run_v2_service.app[0].project
  location = google_cloud_run_v2_service.app[0].location
  name     = google_cloud_run_v2_service.app[0].name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
