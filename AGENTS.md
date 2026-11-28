# Taskboard agent rules

- Never commit or push to `main`. `main` is protected (required checks: `test`, `docker`, and `check`; branch must be up to date; no bypass). Every change goes through a PR.
- One Jira story per branch:
  - Branch: `DEV-<n>-short-words`
  - Commit: `DEV-<n> message`
  - PR title: `DEV-<n>: message` (the Jira key `check` job fails PRs without a `DEV-<n>` key)
- Run lint and tests before every push:
  - `ruff check . && ruff format --check . && pytest --cov=app --cov-fail-under=80`
  - Keep the 80% coverage gate and add tests with every change.
- Fill in `.github/pull_request_template.md` and link the Jira issue (`DEV-<n>`).
- Never merge PRs. The owner reviews and merges.
- Never add URL paths ending in `z`, or starting with `/_ah/` or `/eventlog` (Cloud Run reserves them).
- No secrets in code, logs, PRs, or chat. GitHub repo variables hold non-secret Google Cloud IDs, and deploys use Workload Identity Federation (no service-account keys).
- Ask before changing `infra/`, IAM roles, branch protection, or `.github/workflows/deploy.yml`.
- Ask before any action in Google Cloud or Jira that costs money, deletes something, or cannot be undone.
- Jira workflow (when Atlassian MCP is connected): transition IDs are To Do `11`, In Progress `21`, In Review `31`, In QA `41`, Done `51`; story points field is `customfield_10036`; sprint field is `customfield_10020`. Move a story to In Progress when starting and In Review when its PR is open; ask before moving anything to Done.
