#!/usr/bin/env bash
# One-time GitHub setup for Taskboard: creates the repo, pushes the code,
# protects main and adds a "production" environment for the deploy job.
#
# Usage (from the project root, with the GitHub CLI signed in: gh auth login):
#   ./infra/github-setup.sh <GITHUB_OWNER/REPO> [private|public]

set -euo pipefail

REPO="${1:?Usage: $0 GITHUB_OWNER/REPO [private|public]}"
VISIBILITY="${2:-private}"

step() { printf '\n==> %s\n' "$*"; }

gh auth status >/dev/null

step "Local git repo"
if [ ! -d .git ]; then
  git init -b main
  git add .
  git commit -m "DEV-1 Initial project scaffold"
fi

step "GitHub repo ${REPO} (${VISIBILITY})"
if gh repo view "$REPO" >/dev/null 2>&1; then
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/${REPO}.git"
  git push -u origin main
else
  gh repo create "$REPO" "--${VISIBILITY}" --source . --remote origin --push
fi

step "Jira project key variable"
gh variable set JIRA_PROJECT_KEY --repo "$REPO" --body "${JIRA_PROJECT_KEY:-DEV}"

step "Production environment"
gh api --method PUT "repos/${REPO}/environments/production" >/dev/null

step "Protect main: PRs only, CI and Jira-key checks must pass"
# Branch protection on private repos needs a paid GitHub plan; on Free it is skipped.
if ! gh api --method PUT "repos/${REPO}/branches/main/protection" --input - >/dev/null <<'JSON'
{
  "required_status_checks": { "strict": true, "contexts": ["test", "docker", "check"] },
  "enforce_admins": false,
  "required_pull_request_reviews": { "required_approving_review_count": 0 },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
JSON
then
  echo "Could not protect main (a private repo on GitHub Free can't). Make it public or upgrade, then re-run."
fi

printf '\nDone: https://github.com/%s\n' "$REPO"
