#!/usr/bin/env bash
# Build, push and deploy the Resume Tailoring Desk to Cloud Run.
#
# Usage:   scripts/deploy.sh [tag]        (tag defaults to a timestamp)
# Needs:   gcloud (logged in), docker (running), terraform, and terraform/terraform.tfvars
#
# Steps:
#   1. Terraform creates the registry, the secret and the service account (you confirm with "yes")
#   2. If the secret is empty, you paste the LLM API key once (hidden input, never written to disk)
#   3. Docker builds the image for linux/amd64 and pushes it to Artifact Registry
#   4. Terraform deploys that image to Cloud Run (you confirm with "yes") and prints the URL
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TAG="${1:-$(date +%Y%m%d-%H%M%S)}"
TF="$ROOT/terraform"

if [ ! -f "$TF/terraform.tfvars" ]; then
  echo "Missing terraform/terraform.tfvars. Copy terraform/terraform.tfvars.example and set project_id." >&2
  exit 1
fi

cd "$TF"
terraform init -input=false >/dev/null

echo "== 1/4 Registry, secret and service account"
terraform apply -input=false \
  -target=google_artifact_registry_repository.repo \
  -target=google_secret_manager_secret_iam_member.run_reads_key

REPO="$(terraform output -raw image_repo)"
SECRET="$(terraform output -raw secret_name)"
PROJECT="$(echo "$REPO" | cut -d/ -f2)"
IMAGE="$REPO/resume-desk:$TAG"

echo "== 2/4 API key in Secret Manager"
if [ -z "$(gcloud secrets versions list "$SECRET" --project "$PROJECT" --filter=state=enabled --limit=1 --format='value(name)')" ]; then
  read -r -s -p "Paste the LLM API key (input hidden): " KEY; echo
  printf '%s' "$KEY" | gcloud secrets versions add "$SECRET" --project "$PROJECT" --data-file=-
  unset KEY
else
  echo "Secret $SECRET already has a key. To replace it: gcloud secrets versions add $SECRET --data-file=-"
fi

echo "== 3/4 Build and push $IMAGE"
gcloud auth configure-docker "${REPO%%/*}" --quiet >/dev/null
docker build --platform linux/amd64 -t "$IMAGE" "$ROOT"
docker push "$IMAGE"

echo "== 4/4 Deploy to Cloud Run"
# Remember the image so a plain `terraform apply` or `terraform destroy` later sees the same config.
printf 'image = "%s"\n' "$IMAGE" > "$TF/image.auto.tfvars"
terraform apply -input=false

URL="$(terraform output -raw url)"
echo
echo "Deployed: $URL"
curl -fsS "$URL/healthz" && echo
echo "When you're done (after grading): cd terraform && terraform destroy"
