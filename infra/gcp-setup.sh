#!/usr/bin/env bash
# One-time Google Cloud setup for Taskboard.
#
# Creates: Artifact Registry repo, a deployer and a runtime service account,
# and a Workload Identity Federation pool so GitHub Actions can deploy
# without any stored key. Safe to re-run: existing resources are kept.
#
# Usage:
#   gcloud auth login
#   ./infra/gcp-setup.sh <PROJECT_ID> <GITHUB_OWNER/REPO> [REGION]
# Example:
#   ./infra/gcp-setup.sh my-taskboard-123 sourabha/taskboard asia-south1

set -euo pipefail

PROJECT_ID="${1:?Usage: $0 PROJECT_ID GITHUB_OWNER/REPO [REGION]}"
GITHUB_REPO="${2:?Usage: $0 PROJECT_ID GITHUB_OWNER/REPO [REGION]}"
REGION="${3:-asia-south1}"

AR_REPO="taskboard"
DEPLOY_SA_NAME="taskboard-deployer"
RUNTIME_SA_NAME="taskboard-runtime"
POOL="github"
PROVIDER="github-oidc"

DEPLOY_SA="${DEPLOY_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
RUNTIME_SA="${RUNTIME_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

step() { printf '\n==> %s\n' "$*"; }
exists() { "$@" >/dev/null 2>&1; }

gcloud config set project "$PROJECT_ID" >/dev/null
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"

step "Enabling APIs"
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  iamcredentials.googleapis.com \
  sts.googleapis.com \
  secretmanager.googleapis.com \
  firestore.googleapis.com

step "Artifact Registry repo: ${AR_REPO} (${REGION})"
exists gcloud artifacts repositories describe "$AR_REPO" --location "$REGION" ||
  gcloud artifacts repositories create "$AR_REPO" \
    --repository-format docker --location "$REGION" \
    --description "Taskboard container images"

step "Cleanup policy: keep the 10 newest images, delete older ones after 7 days"
# Keeps storage inside Artifact Registry's 0.5 GB free tier. Keep rules win over delete rules.
POLICY_FILE="$(mktemp)"
cat > "$POLICY_FILE" <<'JSON'
[
  {"name": "keep-newest-10", "action": {"type": "Keep"}, "mostRecentVersions": {"keepCount": 10}},
  {"name": "delete-older", "action": {"type": "Delete"}, "condition": {"olderThan": "7d"}}
]
JSON
gcloud artifacts repositories set-cleanup-policies "$AR_REPO" --location "$REGION" \
  --policy "$POLICY_FILE" >/dev/null
rm -f "$POLICY_FILE"

step "Service accounts"
exists gcloud iam service-accounts describe "$DEPLOY_SA" ||
  gcloud iam service-accounts create "$DEPLOY_SA_NAME" --display-name "Taskboard deployer (GitHub Actions)"
exists gcloud iam service-accounts describe "$RUNTIME_SA" ||
  gcloud iam service-accounts create "$RUNTIME_SA_NAME" --display-name "Taskboard runtime (Cloud Run)"

step "Firestore database (Native mode, ${REGION})"
exists gcloud firestore databases describe --database="(default)" ||
  gcloud firestore databases create --database="(default)" --location="$REGION" --type=firestore-native

step "Runtime permissions (least privilege)"
# datastore.user: read/write tasks in Firestore; no other project roles
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member "serviceAccount:${RUNTIME_SA}" --role roles/datastore.user --condition None >/dev/null

step "Deployer permissions (least privilege)"
# run.admin: deploy services and allow public access to this demo app
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member "serviceAccount:${DEPLOY_SA}" --role roles/run.admin --condition None >/dev/null
# Push images to this one repository only
gcloud artifacts repositories add-iam-policy-binding "$AR_REPO" --location "$REGION" \
  --member "serviceAccount:${DEPLOY_SA}" --role roles/artifactregistry.writer >/dev/null
# Deploy as the runtime account (and only that account)
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_SA" \
  --member "serviceAccount:${DEPLOY_SA}" --role roles/iam.serviceAccountUser >/dev/null

step "Workload Identity Federation for ${GITHUB_REPO}"
exists gcloud iam workload-identity-pools describe "$POOL" --location global ||
  gcloud iam workload-identity-pools create "$POOL" --location global \
    --display-name "GitHub Actions"
exists gcloud iam workload-identity-pools providers describe "$PROVIDER" \
  --workload-identity-pool "$POOL" --location global ||
  gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" \
    --workload-identity-pool "$POOL" --location global \
    --issuer-uri "https://token.actions.githubusercontent.com" \
    --attribute-mapping "google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
    --attribute-condition "assertion.repository=='${GITHUB_REPO}'"

# Only workflows in this repo may act as the deployer
gcloud iam service-accounts add-iam-policy-binding "$DEPLOY_SA" \
  --role roles/iam.workloadIdentityUser \
  --member "principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/attribute.repository/${GITHUB_REPO}" \
  >/dev/null

WIF_PROVIDER="projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}/providers/${PROVIDER}"

step "Optional: Sentry DSN secret"
if [ -n "${SENTRY_DSN:-}" ]; then
  exists gcloud secrets describe sentry-dsn ||
    gcloud secrets create sentry-dsn --replication-policy automatic
  printf '%s' "$SENTRY_DSN" | gcloud secrets versions add sentry-dsn --data-file=- >/dev/null
  gcloud secrets add-iam-policy-binding sentry-dsn \
    --member "serviceAccount:${RUNTIME_SA}" --role roles/secretmanager.secretAccessor >/dev/null
  USE_SENTRY=true
  echo "Stored sentry-dsn in Secret Manager."
else
  USE_SENTRY=false
  echo "Skipped (run again with SENTRY_DSN=... to add it)."
fi

step "GitHub repository variables"
VARS=(
  "GCP_PROJECT_ID=${PROJECT_ID}"
  "GCP_REGION=${REGION}"
  "GCP_WIF_PROVIDER=${WIF_PROVIDER}"
  "GCP_DEPLOY_SA=${DEPLOY_SA}"
  "GCP_RUNTIME_SA=${RUNTIME_SA}"
  "USE_SENTRY=${USE_SENTRY}"
)
if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
  for kv in "${VARS[@]}"; do
    gh variable set "${kv%%=*}" --repo "$GITHUB_REPO" --body "${kv#*=}"
  done
  echo "Set ${#VARS[@]} variables on ${GITHUB_REPO}."
else
  echo "gh CLI not signed in. Add these under Settings -> Secrets and variables -> Actions -> Variables:"
  printf '  %s\n' "${VARS[@]}"
fi

printf '\nDone. Push to main and the Deploy workflow will ship to Cloud Run.\n'
