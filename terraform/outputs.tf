output "image_repo" {
  description = "Push images here: <image_repo>/resume-desk:<tag>"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.repo.repository_id}"
}

output "secret_name" {
  description = "Add the API key with: gcloud secrets versions add <secret_name> --data-file=-"
  value       = google_secret_manager_secret.llm_key.secret_id
}

output "url" {
  description = "Public URL of the app (after the second apply)."
  value       = local.deploy ? google_cloud_run_v2_service.app[0].uri : "not deployed yet: set image and apply again"
}
