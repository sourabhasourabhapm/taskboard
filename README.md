# Taskboard: a sample project with the full dev cycle

A small task-tracking web app (FastAPI + a plain HTML board) wired up end to end:

```
Jira ticket ──► branch + commits ──► pull request ──► CI ──► merge ──► Cloud Run ──► Sentry
   ▲                                                                                  │
   └──────────────────────────── errors become new Jira bugs ◄─────────────────────────┘
```

| Stage   | Tool                                  | In this repo                                   |
|---------|---------------------------------------|------------------------------------------------|
| Govern  | Confluence                            | `docs/` – business case, charter, plan, risks, ADR, test strategy, DoR/DoD, release checklist |
| Plan    | Jira Free (project key `DEV`)         | `jira/backlog.csv` – 4 features (epics), 15 stories, 3 sprints |
| Build   | GitHub                                | `app/`, `tests/`, PR template                  |
| Test    | GitHub Actions                        | `.github/workflows/ci.yml`, `jira-key.yml`     |
| Deploy  | Google Cloud Run + Artifact Registry  | `Dockerfile`, `deploy.yml`, `infra/gcp-setup.sh` |
| Monitor | Sentry (optional)                     | `SENTRY_DSN` hook in `app/main.py`             |

---

## How the work is organised

Enterprise hierarchy on Jira Free, which stops at Epic:

| Level | Where it lives |
|---|---|
| **Initiative** `INIT-taskboard` | Business case and charter pages in Confluence, plus the label `INIT-taskboard` on every Jira item |
| **Feature** | Jira Epic: Project foundation, Task API, Web UI, Deploy and operate |
| **Story** | Jira Story with acceptance criteria, labelled with its sprint |
| **Task** | Jira Sub-task |

The lifecycle runs Business case → Charter → Plan → Sprints 0–2 → Go/No-Go → Release → Hypercare → Closure. The documents for each step are in [`docs/`](docs/README.md).

## 0. What you need

- Accounts: **GitHub**, **Google Cloud** project with billing on, **Jira Cloud** site (the free plan is fine), optionally **Sentry** (free plan).
- On your computer: `git`, Python 3.11+, Docker, the GitHub CLI (`gh auth login`) and the Google Cloud CLI (`gcloud auth login`).

## 1. Run it locally (5 min)

```bash
make install            # creates .venv and installs dependencies
source .venv/bin/activate
make test               # 11 tests
make run                # open http://localhost:8080
```

## 2. Jira: plan the work (10 min)

1. Create a **Scrum** project named *Taskboard* with key **`DEV`**. Add the statuses *In Review* and *In QA* so the board reads To Do → In Progress → In Review → In QA → Done.
2. Generate and import the backlog:
   ```bash
   python jira/make_backlog.py      # writes jira/backlog.csv
   ```
   In Jira: **Settings ⚙ → System → External system import → CSV** (team-managed projects: **⋯ → Import issues**).
   Map *Issue Id → Issue ID*, *Parent Id → Parent ID*, and the other columns to the fields with the same names. You get 4 features (epics) and 15 stories, each labelled `INIT-taskboard` and with its sprint (`sprint-1`, `sprint-2`, `sprint-3`, `next-release`).
3. Install the **GitHub for Jira** app (Atlassian Marketplace) and connect your GitHub account. Branches, commits, PRs and deployments that carry a `DEV-` key then show on the ticket.
4. `.github/ISSUE_TEMPLATE/config.yml` already points at the DEV board on sourabhapm.atlassian.net; change it if you use another site.

## 3. GitHub: create the repo (5 min)

```bash
chmod +x infra/*.sh
./infra/github-setup.sh <your-github-user>/taskboard private
```

This creates the repo, pushes the code, adds a `production` environment and protects `main` (PRs only; `test`, `docker` and the Jira-key `check` must pass).
On GitHub Free, branch protection needs a **public** repo; the script tells you if it was skipped.

## 4. Google Cloud: allow GitHub to deploy (10 min)

```bash
./infra/gcp-setup.sh <your-gcp-project-id> <your-github-user>/taskboard asia-south1
```

What it sets up:

- **Artifact Registry** repo `taskboard` for container images.
- **`taskboard-deployer`** service account: can deploy Cloud Run, push to this one image repo and act as the runtime account. Nothing else.
- **`taskboard-runtime`** service account: what the app runs as. Has `roles/datastore.user` for Firestore (plus Secret Accessor on `sentry-dsn` if Sentry is enabled).
- **Workload Identity Federation**: GitHub Actions in *your repo only* can sign in as the deployer. No service-account key is ever created or stored.
- The six GitHub repo variables the deploy workflow needs (set for you if `gh` is signed in, otherwise printed).

## 5. First deploy

Push to `main` (or run **Actions → Deploy → Run workflow**). After CI passes, the Deploy workflow builds the image once, deploys `taskboard-staging` and checks `/health`, then promotes that exact image to `taskboard` (production) and checks `/health`. Both URLs appear in the run summary.

The service is public (`--allow-unauthenticated`) and capped at one instance, which keeps it inside Cloud Run's free tier for a demo.
In production (`APP_ENV=prod`), tasks are stored in **Google Firestore** (`STORAGE_BACKEND=firestore`); local runs and tests default to SQLite (`STORAGE_BACKEND=sqlite`).

## 6. Sentry (optional, 5 min)

1. Create a Sentry project (platform: Python / FastAPI) and copy its DSN.
2. `SENTRY_DSN='https://…' ./infra/gcp-setup.sh <project-id> <owner>/taskboard asia-south1`
   This stores the DSN in Secret Manager, lets only the runtime account read it, and sets `USE_SENTRY=true`.
3. Redeploy. Errors now arrive in Sentry tagged with the release (the git SHA). In Sentry, add the Jira integration so an error can become a `DEV` bug in one click.

## 6b. Uptime check and alert (optional, 2 min)

`ALERT_EMAIL='you@example.com' ./infra/gcp-setup.sh <project-id> <owner>/taskboard asia-south1` creates a Cloud Monitoring uptime check on `/health` (never `/healthz`, which Cloud Run reserves) and sends an email if `/health` fails for 5 minutes.

## 7. The daily loop

See [CONTRIBUTING.md](CONTRIBUTING.md). In short:

1. Pick a ticket, e.g. **DEV-11 Due dates on tasks** (keys depend on import order), and move it to *In Progress*.
2. `git switch -c DEV-11-due-dates`
3. Commit with the key: `git commit -m "DEV-11 Add due_date field"`
4. Open a PR titled `DEV-11: Due dates on tasks`. CI and the Jira-key check run.
5. Merge. Deploy runs automatically; Jira shows the deployment on the ticket.
6. Watch Sentry. A new error becomes a new `DEV` bug, and the loop starts again.

## Clean up

```bash
gcloud run services delete taskboard --region asia-south1
gcloud artifacts repositories delete taskboard --location asia-south1
```
