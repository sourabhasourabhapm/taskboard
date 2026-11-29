# Taskboard knowledge transfer: Jira, GitHub, Google Cloud dev cycle

28 Nov 2026 · Sourabha · Live copy: https://claude.ai/artifact/TdUjhUvypJWhmhk2mqYciK

## 1. Summary

**Taskboard** is a sample web app used to run a full, enterprise-style development cycle with GitHub, Google Cloud and Jira wired together. It is a small to-do board (To Do / In Progress / Done) built with FastAPI and a static HTML page.

**Where things stand (28 Nov 2026):**

- **Live:** https://taskboard-838122282492.asia-south1.run.app — the board loads and works.
- **Code:** public GitHub repo, protected `main`, CI (lint, tests, Docker build) required on every PR.
- **Deploy:** automatic to Google Cloud Run after CI passes on `main`, using keyless Workload Identity Federation.
- **Plan:** Jira Scrum board with 4 features (epics), 15 stories across 3 sprints and a backlog. Sprint 1 is active.
- **One open defect:** the deploy smoke test calls `/healthz`, which Cloud Run reserves, so the step reports 404 even though the app is up. Fix is a one-line rename (see section 8).

**Process followed:** business case → charter → project plan → backlog → sprints → dev (branch + PR) → CI → deploy → release checklist. All documents are in this `docs/` folder.

## 2. Systems, accounts and IDs

No passwords, keys or tokens are stored anywhere in this setup. Deploys use short-lived tokens from GitHub's OIDC identity.

| System | Item | Value |
| --- | --- | --- |
| GitHub | Account | `sourabhasourabhapm` |
| GitHub | Repo (public) | https://github.com/sourabhasourabhapm/taskboard |
| Google Cloud | Project name / ID | Taskboard / `taskboard-sourabha` |
| Google Cloud | Project number | `838122282492` |
| Google Cloud | Region | `asia-south1` (Mumbai) |
| Google Cloud | Cloud Run service | `taskboard` |
| Google Cloud | Live URL | https://taskboard-838122282492.asia-south1.run.app |
| Google Cloud | Artifact Registry | `asia-south1-docker.pkg.dev/taskboard-sourabha/taskboard/taskboard` |
| Google Cloud | Deployer service account | `taskboard-deployer@taskboard-sourabha.iam.gserviceaccount.com` |
| Google Cloud | Runtime service account | `taskboard-runtime@taskboard-sourabha.iam.gserviceaccount.com` |
| Google Cloud | WIF provider | `projects/838122282492/locations/global/workloadIdentityPools/github/providers/github-oidc` |
| Google Cloud | Billing | Free trial credit ₹28,569, ends about 26 Feb 2027 |
| Google Cloud | Budget alert | ₹1,000/month, emails at 50/90/100% (alerts only, no spending cap) |
| Jira | Site | https://sourabhapm.atlassian.net |
| Jira | Space / key | Taskboard / `DEV` (project id 10033), company-managed Scrum |
| Jira | Board | https://sourabhapm.atlassian.net/jira/software/c/projects/DEV/boards/34 |
| Jira | Cloud ID | `3051d27a-03d3-4caf-a700-ef2f88c57276` |
| Confluence | Site | https://sourabhapm.atlassian.net/wiki (Free, installed, empty) |

**GitHub repo variables** (Settings → Secrets and variables → Actions → Variables): `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_WIF_PROVIDER`, `GCP_DEPLOY_SA`, `GCP_RUNTIME_SA`, `USE_SENTRY=false`. These are not secrets. There are no repo secrets.

The other Google Cloud project, AgentTube (`feisty-coast-509118-k6`), and the Jira space SCRUM (Presento App Board) are unrelated and were not touched.

## 3. Repo guide

```
taskboard/
├── app/
│   ├── main.py          # FastAPI app: create_app(), routes, optional Sentry
│   ├── store.py         # TaskStore (SQLite, thread-safe)
│   └── static/index.html  # the board UI (plain HTML + JS)
├── tests/test_api.py    # 11 API tests, ~92% coverage
├── Dockerfile           # python:3.12-slim, non-root user, listens on $PORT
├── Makefile             # shortcuts for the common commands
├── requirements*.txt
├── pyproject.toml       # ruff + pytest config
├── .github/
│   ├── workflows/ci.yml, jira-key.yml, deploy.yml
│   ├── pull_request_template.md
│   └── ISSUE_TEMPLATE/config.yml  # sends issues to the Jira board
├── infra/
│   ├── gcp-setup.sh     # one-time Google Cloud setup (already run)
│   └── github-setup.sh  # optional gh-based repo setup (not used)
├── jira/make_backlog.py, backlog.csv  # the backlog that was loaded into Jira
└── docs/01–09 + README.md  # business case, charter, plan, risks, ADR, test strategy, DoR/DoD, release checklist, this KT
```

**API**

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | The board page |
| GET | `/healthz` | `{status, version, env}` (to be renamed to `/health`, see section 8) |
| GET / POST | `/api/tasks` | List (optional `?status=`) / create (title 1–200 chars) |
| GET / PATCH / DELETE | `/api/tasks/{id}` | Read / update title or status / delete |

Status is one of `todo`, `in_progress`, `done`.

**Run locally**

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload      # http://127.0.0.1:8000
ruff check . && ruff format --check .
pytest --cov=app --cov-fail-under=80
```

**Config (environment variables):** `PORT` (set by Cloud Run), `APP_ENV`, `APP_VERSION` (set by deploy to the commit SHA), `DB_PATH` (SQLite file; defaults to in-memory), `LOG_LEVEL`, `SENTRY_DSN` (optional; Sentry is only switched on if this is set).

**Storage caveat:** tasks live inside the container, so they are lost on every deploy or restart. Story DEV-13 moves storage to Firestore.

**Naming rules (enforced):** branch `DEV-<n>-short-words`, commits `DEV-<n> message`, PR title `DEV-<n>: message`. The Jira key check fails any PR whose title does not start with a `DEV-` key.

## 4. CI/CD

**Flow:** feature branch → PR into `main` → CI + Jira key check must pass → owner merges → CI runs again on `main` → Deploy runs automatically → new Cloud Run revision.

| Workflow | File | Trigger | What it does |
| --- | --- | --- | --- |
| CI | `ci.yml` | Every PR and push to `main` | Job `test`: ruff lint + format check, pytest with 80% coverage gate. Job `docker`: builds the image, runs it, curls the health endpoint inside the container. |
| Jira key check | `jira-key.yml` | PR opened/edited | Job `check`: PR title must match `^DEV-[0-9]+`. Key comes from repo variable `JIRA_PROJECT_KEY` (defaults to `DEV`). |
| Deploy | `deploy.yml` | After CI succeeds on a push to `main`, or manually (Actions → Deploy → Run workflow) | Signs in to Google Cloud via WIF, builds and pushes the image tagged with the first 12 chars of the SHA, runs `gcloud run deploy`, then a smoke test. |

**Deploy guard:** Deploy only runs when `GCP_WIF_PROVIDER` is set, and for automatic runs only when CI passed on a push from this repo (not a fork).

**Branch protection on `main`:** PR required; required checks `test`, `docker`, `check`; branch must be up to date; no bypass (applies to the owner too); no force-push or deletion. Required approvals are **off** because there is a single developer.

**Deploy settings:** `--max-instances 1`, `--allow-unauthenticated` (public), env `APP_ENV=prod`, `APP_VERSION=<sha>`, runs as the runtime service account. If `USE_SENTRY=true`, it also mounts secret `sentry-dsn` as `SENTRY_DSN`.

**Rollback:** in Cloud Run → taskboard → Revisions, send 100% traffic to the previous revision, or run `gcloud run services update-traffic taskboard --region asia-south1 --to-revisions <REVISION>=100`. Details in `docs/08`.

**Actions versions:** checkout@v6, setup-python@v6, google-github-actions/auth@v3, setup-gcloud@v3 (Node 24, no deprecation warnings).

## 5. Google Cloud

Everything was created by `infra/gcp-setup.sh taskboard-sourabha sourabhasourabhapm/taskboard asia-south1`. The script is safe to re-run.

**APIs enabled:** Cloud Run, Artifact Registry, IAM Credentials, Security Token Service, Secret Manager.

**How GitHub signs in (Workload Identity Federation):**

1. The Deploy job asks GitHub for a short-lived OIDC token.
2. Google's pool `github` / provider `github-oidc` accepts it only if the token's repository is `sourabhasourabhapm/taskboard` (attribute condition).
3. The job then acts as the deployer service account for about an hour. No JSON key exists anywhere.

**Least-privilege roles:**

| Account | Roles |
| --- | --- |
| `taskboard-deployer` | Cloud Run Admin (project); Artifact Registry Writer (on the `taskboard` repo only); Service Account User (on the runtime account only); Workload Identity User for the GitHub repo |
| `taskboard-runtime` | None today. Add Cloud Datastore User for Firestore (DEV-13) and Secret Accessor on `sentry-dsn` if Sentry is used. |

**Artifact Registry:** Docker repo `taskboard` with a cleanup policy that keeps the 10 newest images and deletes older ones after 7 days, to stay inside the free 0.5 GB.

**Cost:** Cloud Run with max 1 instance and scale-to-zero sits inside the always-free tier for this traffic. The budget alert (₹1,000/month) only emails; it does not stop spending. Free-trial credit ends around 26 Feb 2027 — decide before then whether to upgrade to a paid account.

**Useful commands:**

```
gcloud config set project taskboard-sourabha
gcloud run services describe taskboard --region asia-south1
gcloud run revisions list --service taskboard --region asia-south1
gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="taskboard"' --limit 50
```

## 6. Jira

**Hierarchy on Jira Free:** Initiative = the charter (`docs/02`) plus label `INIT-taskboard` on every issue → Feature = Epic → Story → Sub-task. (A real Initiative issue type needs Jira Premium.)

**Workflow and transition IDs:** To Do (11) → In Progress (21) → In Review (31) → In QA (41) → Done (51).

**Field IDs you will need from an API or MCP tool:** Story points = `customfield_10036` (the board's estimate field; not 10016). Sprint = `customfield_10020`. Epic type id 10000, Story type id 10005. Owner account id `712020:288a1fe2-35b4-4ff0-8251-9e5dd7af2243`.

**Features (epics):** DEV-1 Project foundation · DEV-2 Task API · DEV-3 Web UI · DEV-4 Deploy and operate.

| Sprint | Dates | Stories | Points | Status |
| --- | --- | --- | --- | --- |
| DEV Sprint 1 (id 3) | 28 Nov – 4 Dec 2026 | DEV-5 Protect main · DEV-6 CI · DEV-7 Link Jira and GitHub · DEV-8 Google Cloud setup | 6 | **Active.** DEV-5 and DEV-6 Done; DEV-8 In Progress (work is finished, can move to Done); DEV-7 To Do |
| DEV Sprint 2 (id 4) | 7 – 18 Dec | DEV-9 CRUD endpoints · DEV-10 Filter by status · DEV-11 Three-column board · DEV-12 Auto-deploy to Cloud Run | 10 | Planned. Code for 9–11 already exists in the scaffold and needs review against acceptance criteria; DEV-12 is working except the smoke test |
| DEV Sprint 3 (id 5) | 4 – 15 Jan 2027 | DEV-13 Firestore (go-live blocker) · DEV-14 Staging · DEV-15 Sentry · DEV-16 Uptime check | 14 | Planned |
| Backlog | next release | DEV-17 Due dates · DEV-18 Drag and drop · DEV-19 Empty and error states | 8 | Not scheduled |

Every story has "As a … I want … so that …" plus Given/When/Then acceptance criteria. The same backlog is in `jira/backlog.csv`.

**Milestones:** go-live 18 Jan 2027, project closure 5 Feb 2027 (see `docs/03`).

**Not yet linked:** the GitHub for Jira app (DEV-7). Until it is installed, branches, commits and PRs do not show on Jira tickets automatically.

## 7. Status and open items

**Done**

- Jira space DEV, Scrum board 34, 4 epics, 15 stories with points and acceptance criteria, 3 sprints; Sprint 1 started.
- GitHub repo created, code pushed, CI green, `main` protected (direct push tested and refused).
- PR #1 (DEV-6: Node 24 actions and deploy guard) merged.
- Google Cloud project linked to billing, budget alert set, APIs enabled, service accounts and WIF created, cleanup policy on.
- First Cloud Run deploy succeeded (revision `taskboard-00001-xrw`); the board is live and usable.
- Confluence Free added to the Atlassian site.
- Project documents in `docs/`; a go-live plan doc in Claude.

**Open, in priority order**

| # | Item | Jira | Next step |
| --- | --- | --- | --- |
| 1 | Smoke test fails with 404 on `/healthz` | DEV-12 | Rename the endpoint to `/health` (section 8), open a PR, merge, confirm Deploy goes green |
| 2 | DEV-8 still In Progress | DEV-8 | Move to Done: setup ran, no service-account keys exist, deploy authenticated via WIF |
| 3 | GitHub for Jira not installed | DEV-7 | Install the "GitHub for Atlassian" app from the Atlassian Marketplace and connect the `sourabhasourabhapm` account |
| 4 | Tasks are lost on each deploy | DEV-13 | Move TaskStore to Firestore (Native mode, asia-south1); give runtime account `roles/datastore.user` only |
| 5 | Docs not in Confluence | – | Create a Taskboard space and publish `docs/01–09`; the Claude connector returned 403, so do it from a new chat or by hand |
| 6 | Sprint 2 stories partly built | DEV-9–11 | Check the existing code against each story's acceptance criteria (e.g. phone layout for DEV-11) and close what passes |
| 7 | Staging, Sentry, uptime check | DEV-14–16 | Sprint 3. Uptime check must point at `/health`, not `/healthz` |

## 8. Known issues and gotchas

**`/healthz` returns 404 on Cloud Run (open).** The app works locally and in CI, but Cloud Run's front end answers `/healthz` itself and never passes it to the container. Google's known-issues page (https://cloud.google.com/run/docs/known-issues) says to avoid all URL paths that end in `z`. Fix:

- `app/main.py`: change `@app.get("/healthz")` to `@app.get("/health")`.
- `tests/test_api.py`: update the health test.
- `.github/workflows/ci.yml` (docker job) and `deploy.yml` (smoke test): curl `/health`.
- `README.md`, `docs/06` and `docs/08`.
- Never add another path ending in `z` (also avoid `/_ah/*` and `/eventlog`).

**Jira**

- Story points must go in `customfield_10036`. Writing 10016 succeeds but the board shows nothing.
- Assignee is not on the transition screen: transition first, then edit the assignee.

**GitHub**

- `main` cannot be pushed to by anyone, including the owner. Always branch and PR.
- A PR whose title lacks `DEV-<n>` fails the `check` job and cannot merge.
- The PR branch must be up to date with `main` before merging (use "Update branch").
- Environment `production` is created automatically by the first Deploy run.

**Google Cloud**

- Task data disappears on every deploy until DEV-13 ships.
- The budget alert does not cap spend. Keep `--max-instances 1`.
- Free trial ends around 26 Feb 2027.
- Console pages are heavy; if one hangs, open it in a new tab.

**Claude-specific limits seen in this setup** (may not apply to Antigravity)

- Claude's GitHub access could not create repos, set Actions variables, edit branch protection or merge to `main`; those were done in the browser or by the owner.
- The Atlassian connector used by Claude is on a V1 endpoint that stops working on 1 Mar 2027. Reconnect it from Claude's connector directory (or use `https://mcp.atlassian.com/v2/mcp`).
- Confluence calls returned 403 in that chat even after Confluence was added; a fresh chat or reconnect should clear it.

## 9. Handover to Antigravity

**Step 1 — Open the repo on your machine**

```
git clone https://github.com/sourabhasourabhapm/taskboard.git
cd taskboard
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
```

Then open the `taskboard` folder as the workspace in Antigravity. Sign in to GitHub on the machine (`gh auth login` or Git Credential Manager) so the agent can push branches.

**Step 2 — Give the agent the house rules.** Antigravity reads an `AGENTS.md` (or `GEMINI.md`) in the workspace root, and `.agents/rules/*.md`. Add this file as `AGENTS.md` in the first PR:

```
# Taskboard agent rules
- Never commit or push to main. main is protected; every change goes through a PR.
- One Jira story per branch. Branch: DEV-<n>-short-words. Commit: "DEV-<n> message". PR title: "DEV-<n>: message".
- Before pushing: ruff check . && ruff format --check . && pytest --cov=app --cov-fail-under=80
- Fill in the PR template; link the Jira issue.
- Do not merge PRs. The owner reviews and merges.
- Never add URL paths ending in "z" (Cloud Run reserves them) or starting with /_ah/.
- No secrets in code, logs or PRs. Use GitHub variables or Google Secret Manager.
- Do not change infra/, IAM roles, branch protection or the deploy workflow without asking.
- Keep the 80% coverage gate; add tests with every change.
```

**Step 3 — Connect Jira (optional but useful).** In Antigravity open the agent panel → … → MCP Servers. Install Atlassian from the MCP Store if listed; otherwise Manage MCP Servers → View raw config and add:

```
{
  "mcpServers": {
    "atlassian": { "serverUrl": "https://mcp.atlassian.com/v2/mcp" }
  }
}
```

Approve the Atlassian sign-in when prompted, choose site `sourabhapm`. Then the agent can read DEV stories and move them (transition ids in section 6). GitHub and Google Cloud MCP servers can be added the same way, but the `gh` and `gcloud` command lines are enough for this project.

**Step 4 — First tasks to give the agent, in order**

1. *DEV-12:* "Rename the `/healthz` endpoint to `/health` everywhere (app, tests, ci.yml, deploy.yml, README, docs). Add AGENTS.md. Open a PR titled `DEV-12: Move health check to /health`." → you merge → check Actions → Deploy is green and https://taskboard-838122282492.asia-south1.run.app/health returns JSON.
2. *Jira housekeeping (you or the agent via MCP):* move DEV-8 to Done.
3. *DEV-9, 10, 11:* "Check the existing code against the acceptance criteria in each story; add missing tests or fixes; one PR per story."
4. *DEV-7:* you install GitHub for Atlassian from the Atlassian Marketplace (needs your sign-in in both places; not an agent task).
5. *DEV-13:* "Replace the SQLite TaskStore with a Firestore store behind the same interface; keep SQLite for tests; add the datastore.user role to the runtime account in infra/gcp-setup.sh." You create the Firestore database (Native mode, asia-south1) and run the IAM change.

**Prompt to paste at the start of an Antigravity session:**

> You are working on Taskboard (FastAPI + Cloud Run). Read AGENTS.md, README.md and docs/03-project-plan.md first. Work only on Jira story DEV-&lt;n&gt;: &lt;title&gt; with these acceptance criteria: &lt;paste&gt;. Create branch DEV-&lt;n&gt;-&lt;words&gt;, make the change with tests, run lint and tests, push, and open a PR. Do not merge.

**Where everything else lives:** project docs in this `docs/` folder; the live copy of this KT doc and the go-live plan in Claude; `claude/taskboard-status.md` in the Developer project.
