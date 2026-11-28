# Taskboard — Detailed User Stories & Backlog Specification

**Initiative:** `INIT-taskboard` — Lightweight team task tracking on a reusable delivery pipeline  
**Jira Project:** `DEV` (`https://sourabhapm.atlassian.net/jira/software/c/projects/DEV/boards/34`)  
**Source of Truth:** [`jira/backlog.csv`](../jira/backlog.csv), [`jira/make_backlog.py`](../jira/make_backlog.py), [`03-project-plan.md`](03-project-plan.md), and [`07-definition-of-ready-and-done.md`](07-definition-of-ready-and-done.md)  
**Total Scope:** 4 Features (Epics) · 15 Stories · **38 story points** (30 points in v1.0 release across Sprints 1–3; 8 points in Next Release backlog)

---

## 1. Epics (Features)

| Jira Key | CSV ID | Feature (Epic) | Description | Stories | Points |
| --- | --- | --- | --- | --- | --- |
| **DEV-1** | `F1` | Project foundation | Repo, CI, Jira links and team workflow | DEV-5, DEV-6, DEV-7 | 4 |
| **DEV-2** | `F2` | Task API | REST API for creating, moving and storing tasks | DEV-9, DEV-10, DEV-13, DEV-17 | 12 |
| **DEV-3** | `F3` | Web UI | Board view in the browser | DEV-11, DEV-18, DEV-19 | 8 |
| **DEV-4** | `F4` | Deploy and operate | Google Cloud Run, staging, monitoring and alerts | DEV-8, DEV-12, DEV-14, DEV-15, DEV-16 | 14 |

> **Jira Free Hierarchy:** Initiative (`INIT-taskboard` label + Charter) → Feature (**Epic**) → **Story** → **Sub-task**.

---

## 2. Sprint Overview & Delivery Roadmap

| Sprint | Dates | Goal | Stories | Points | Current Status |
| --- | --- | --- | --- | --- | --- |
| **DEV Sprint 1** | 28 Nov – 4 Dec 2026 | Pipeline live: every merge is tested | DEV-5, DEV-6, DEV-7, DEV-8 | 6 | **Active** (DEV-5, DEV-6 Done; DEV-8 ready for Done; DEV-7 To Do) |
| **DEV Sprint 2** | 7 – 18 Dec 2026 | MVP board running on Cloud Run | DEV-9, DEV-10, DEV-11, DEV-12 | 10 | **Code Complete** (PRs #3–#6 merged to `main`; ready for Jira Done) |
| *Break* | 19 Dec 2026 – 3 Jan 2027 | — | — | — | — |
| **DEV Sprint 3** | 4 – 15 Jan 2027 | Production-ready: data persists, problems are seen | DEV-13, DEV-14, DEV-15, DEV-16 | 14 | **Planned** (DEV-13 is the go-live blocker) |
| **Next Release** | Unscheduled | Post-v1.0 UX & scheduling enhancements | DEV-17, DEV-18, DEV-19 | 8 | **Backlog** |

---

## 3. Quality Gates (Ready & Done)

### Definition of Ready (before entering a sprint)
- Clear title and `"so that"` business/user value.
- Testable **Given / When / Then** acceptance criteria.
- Linked under a Feature (Epic) with label `INIT-taskboard`.
- Estimated in story points (`<= 5` points; split otherwise).
- Dependencies known and non-blocking; agreed by Product Owner.

### Definition of Done (per story)
- Merged to `main` via PR whose title starts with `DEV-<n>`.
- CI green: `ruff check .`, `ruff format --check .`, `pytest --cov=app --cov-fail-under=80`, Docker build & `/health` check.
- PR reviewed/approved (self-review checklist if solo).
- New behavior covered by tests; docs updated if behavior/setup/config changed.
- Acceptance criteria verified on staging (or production before staging exists in Sprint 3).
- No new Sentry errors in the hour after deploy; Jira ticket in **Done** with PR and deployment linked.

---

## 4. DEV Sprint 1 — Pipeline Live (6 Points)

### DEV-5 (`S1`) · Create GitHub repo and protect main
- **Epic:** DEV-1 (`Project foundation`) | **Priority:** Highest | **Story Points:** 1
- **Labels:** `INIT-taskboard`, `sprint-1`, `setup`
- **Current State:** **Done**

**User Story**  
> As a **developer** I want a **protected main branch** so that **only reviewed, tested code ships**.

**Acceptance Criteria**
1. **Given** the repo exists, **when** I push directly to `main`, **then** GitHub refuses it.
2. **Given** a PR, **when** CI or the Jira-key check fails, **then** it cannot be merged.

**Implementation & Notes**
- Public repo `sourabhasourabhapm/taskboard` created and branch protection enforced on `main` (required checks: `test`, `docker`, `check`; branch must be up to date; no bypass even for owner).

---

### DEV-6 (`S2`) · CI: lint, test and build on every PR
- **Epic:** DEV-1 (`Project foundation`) | **Priority:** Highest | **Story Points:** 2
- **Labels:** `INIT-taskboard`, `sprint-1`, `ci`
- **Current State:** **Done**

**User Story**  
> As a **developer** I want **automatic checks on every PR** so that **mistakes are caught early**.

**Acceptance Criteria**
1. **Given** a PR, **when** it opens, **then** `ruff`, `pytest` (80% coverage gate) and a Docker health check run.
2. **Given** any check fails, **when** I open the PR, **then** the failure is shown with logs.

**Implementation & Notes**
- Implemented in `.github/workflows/ci.yml` (`test` and `docker` jobs, Node 24 actions via PR #1) and `.github/workflows/jira-key.yml` (`check` job).
- Docker health check updated to `/health` in `DEV-12` (PR #3).

---

### DEV-7 (`S3`) · Link Jira and GitHub
- **Epic:** DEV-1 (`Project foundation`) | **Priority:** High | **Story Points:** 1
- **Labels:** `INIT-taskboard`, `sprint-1`, `setup`
- **Current State:** **To Do** *(Owner task — Marketplace app installation)*

**User Story**  
> As a **PM** I want **code activity on Jira tickets** so that **I can see progress without asking**.

**Acceptance Criteria**
1. **Given** a branch, commit or PR with a `DEV` key, **when** it is pushed, **then** it shows on that Jira ticket.
2. **Given** a deploy of that commit, **when** it finishes, **then** the ticket shows the deployment.

**Implementation & Notes**
- Requires installing the **GitHub for Atlassian** app from the Atlassian Marketplace and linking GitHub account `sourabhasourabhapm` (requires owner sign-in in both Jira and GitHub).
- Repo convention already enforces `DEV-<n>` in branch names, commit messages, and PR titles (`.github/workflows/jira-key.yml`).

---

### DEV-8 (`S4`) · Google Cloud project setup
- **Epic:** DEV-4 (`Deploy and operate`) | **Priority:** Highest | **Story Points:** 2
- **Labels:** `INIT-taskboard`, `sprint-1`, `gcp`, `setup`
- **Current State:** **In Progress** in Jira *(Work complete — ready to move to Done)*

**User Story**  
> As a **developer** I want **GitHub to deploy without stored keys** so that **no credential can leak**.

**Acceptance Criteria**
1. **Given** `infra/gcp-setup.sh` has run, **when** the Deploy workflow runs, **then** it signs in through Workload Identity Federation.
2. **Given** the project, **when** I list service-account keys, **then** none exist.

**Implementation & Notes**
- `infra/gcp-setup.sh` provisioned project `taskboard-sourabha` (`asia-south1`), Artifact Registry repo `taskboard` (with cleanup policy), `taskboard-deployer`, `taskboard-runtime`, and Workload Identity Federation pool `github` / provider `github-oidc` restricted to `sourabhasourabhapm/taskboard`.
- Verified working via keyless OIDC in Deploy workflow.

---

## 5. DEV Sprint 2 — MVP Board on Cloud Run (10 Points)

### DEV-9 (`S5`) · CRUD endpoints for tasks
- **Epic:** DEV-2 (`Task API`) | **Priority:** Highest | **Story Points:** 3
- **Labels:** `INIT-taskboard`, `sprint-2`, `api`
- **Current State:** **Merged to `main` (PR #4)** *(Ready to move to Done in Jira)*

**User Story**  
> As a **team member** I want to **add, change and delete tasks** so that **the board stays current**.

**Acceptance Criteria**
1. **Given** a title, **when** I `POST /api/tasks`, **then** a task is created in `'todo'` (`201`).
2. **Given** an empty title, **when** I `POST`, **then** I get `422` and nothing is created.
3. **Given** a missing id, **when** I `GET`, `PATCH` or `DELETE` it, **then** I get `404`.

**Implementation & Notes**
- Implemented in `app/main.py` and `app/store.py` (`GET/POST /api/tasks`, `GET/PATCH/DELETE /api/tasks/{task_id}`).
- PR #4 added `_strip_title` `before` validation on `TaskIn` and `TaskPatch` so blank/whitespace-only titles fail with `422`, and expanded `tests/test_api.py` for `GET` by ID, `PATCH` title updates, `>200`-char rejection, and empty-storage verification after `422`.

---

### DEV-10 (`S6`) · Filter tasks by status
- **Epic:** DEV-2 (`Task API`) | **Priority:** Medium | **Story Points:** 1
- **Labels:** `INIT-taskboard`, `sprint-2`, `api`
- **Current State:** **Merged to `main` (PR #5)** *(Ready to move to Done in Jira)*

**User Story**  
> As a **team member** I want to **list only done tasks** so that **I can see what finished**.

**Acceptance Criteria**
1. **Given** tasks in several statuses, **when** I `GET /api/tasks?status=done`, **then** only done tasks return.

**Implementation & Notes**
- Implemented via `status: Status | None = None` query parameter in `app/main.py` and `TaskStore.list(status)` in `app/store.py`.
- PR #5 expanded `tests/test_api.py` to test filtering across all three statuses (`todo`, `in_progress`, `done`), empty matching results (`200 []`), and invalid/blank status values (`422`).

---

### DEV-11 (`S7`) · Three-column board
- **Epic:** DEV-3 (`Web UI`) | **Priority:** Highest | **Story Points:** 3
- **Labels:** `INIT-taskboard`, `sprint-2`, `ui`
- **Current State:** **Merged to `main` (PR #6)** *(Ready to move to Done in Jira)*

**User Story**  
> As a **team member** I want **To do / In progress / Done columns** so that **status is visible at a glance**.

**Acceptance Criteria**
1. **Given** tasks, **when** I open the board, **then** each is in its status column.
2. **Given** a task, **when** I press the arrows, **then** it moves one column and stays after refresh.
3. **Given** a phone screen, **when** I open the board, **then** the columns stack.

**Implementation & Notes**
- Implemented in `app/static/index.html` with `section[data-status="todo|in_progress|done"]`, `←` / `→` / `✕` buttons, XSS-safe `textContent`, and `@media (max-width: 720px) { main { grid-template-columns:1fr; } }`.
- PR #6 added narrow-screen CSS fixes (`min-width: 0`, `overflow-wrap: anywhere`, `16px` mobile padding), `aria-label` attributes, and tests verifying columns, move controls, mobile CSS, and reload persistence.

---

### DEV-12 (`S8`) · Auto-deploy main to Cloud Run
- **Epic:** DEV-4 (`Deploy and operate`) | **Priority:** Highest | **Story Points:** 3
- **Labels:** `INIT-taskboard`, `sprint-2`, `gcp`, `cd`
- **Current State:** **Deployed & Verified (PR #3)** *(Ready to move to Done in Jira)*

**User Story**  
> As a **developer** I want **main deployed automatically** so that **releases are routine**.

**Acceptance Criteria**
1. **Given** CI passed on `main`, **when** the Deploy workflow runs, **then** the new image is live.
2. **Given** the deploy, **when** `/health` *(originally `/healthz` in CSV)* does not answer `200`, **then** the run fails.

**Implementation & Notes**
- Implemented in `.github/workflows/deploy.yml` (triggers on `CI` `completed` on `main` or `workflow_dispatch`, builds/pushes image tagged with 12-char SHA, deploys to Cloud Run `taskboard` in `asia-south1`, capped at `--max-instances 1`).
- Cloud Run reserves paths ending in `z`; PR #3 (`DEV-12`) moved the endpoint and smoke test to `/health`, and the live service returned `{"status":"ok","version":"e5e973baf425","env":"prod"}`.

---

## 6. DEV Sprint 3 — Production-Ready (14 Points)

### DEV-13 (`S9`) · Persist tasks in Firestore *(Go-Live Blocker)*
- **Epic:** DEV-2 (`Task API`) | **Priority:** Highest | **Story Points:** 5
- **Labels:** `INIT-taskboard`, `sprint-3`, `api`, `gcp`, `go-live-blocker`
- **Current State:** **To Do** *(Blocks Gate 3 / Go-Live)*

**User Story**  
> As a **team member** I want **my tasks kept across deploys** so that **nothing is lost**.

**Acceptance Criteria**
1. **Given** tasks exist, **when** a new version deploys, **then** all tasks are still there.
2. **Given** the runtime service account, **when** I check its roles, **then** it has only `roles/datastore.user`.

**Implementation & Notes**
- Currently tasks live in container-local SQLite (`app/store.py`), so every Cloud Run revision wipe loses all tasks (Risk R1).
- Plan: implement a Firestore-backed store behind the same `TaskStore` interface (keeping SQLite for tests), provision Firestore (Native mode in `asia-south1`), and grant `roles/datastore.user` to `taskboard-runtime` in `infra/gcp-setup.sh` (requires owner approval before editing `infra/` and creating GCP resources).

---

### DEV-14 (`S10`) · Staging environment
- **Epic:** DEV-4 (`Deploy and operate`) | **Priority:** High | **Story Points:** 5
- **Labels:** `INIT-taskboard`, `sprint-3`, `gcp`, `cd`
- **Current State:** **To Do**

**User Story**  
> As **QA** I want a **staging service** so that **I can test before production**.

**Acceptance Criteria**
1. **Given** a merge to `main`, **when** CI passes, **then** staging deploys first.
2. **Given** staging is healthy, **when** production deploys, **then** it uses the same image.

**Implementation & Notes**
- Will extend `.github/workflows/deploy.yml` (requires owner approval before modifying `deploy.yml`) to deploy the built Artifact Registry image to a staging Cloud Run service, verify `/health`, and promote that exact image digest/tag to production.

---

### DEV-15 (`S11`) · Sentry error tracking
- **Epic:** DEV-4 (`Deploy and operate`) | **Priority:** High | **Story Points:** 2
- **Labels:** `INIT-taskboard`, `sprint-3`, `monitoring`
- **Current State:** **To Do**

**User Story**  
> As a **developer** I want **errors reported with the release** so that **I can fix them fast**.

**Acceptance Criteria**
1. **Given** `SENTRY_DSN` is stored, **when** the app raises an error, **then** it appears in Sentry tagged with the git SHA.
2. **Given** a Sentry error, **when** I choose **Create Jira issue**, **then** a `DEV` bug is created.

**Implementation & Notes**
- `init_sentry()` is already wired in `app/main.py` (reads `SENTRY_DSN`, `APP_VERSION`, `APP_ENV`, `traces_sample_rate=0.1`).
- Needs Sentry project setup, `SENTRY_DSN` stored in Google Secret Manager (`USE_SENTRY=true` repo variable, `roles/secretmanager.secretAccessor` on `taskboard-runtime`), and Sentry-Jira integration enabled.

---

### DEV-16 (`S12`) · Uptime check and alert
- **Epic:** DEV-4 (`Deploy and operate`) | **Priority:** High | **Story Points:** 2
- **Labels:** `INIT-taskboard`, `sprint-3`, `monitoring`, `gcp`
- **Current State:** **To Do**

**User Story**  
> As **the PM** I want to **know when the board is down** so that **we can act before users notice**.

**Acceptance Criteria**
1. **Given** `/health` *(originally `/healthz` in CSV)* fails for 5 minutes, **when** the uptime check runs, **then** an email alert is sent.

**Implementation & Notes**
- Configure a Google Cloud Monitoring uptime check + alert policy targeting `https://taskboard-838122282492.asia-south1.run.app/health` (**must use `/health`**, never `/healthz`).

---

## 7. Next Release Backlog (8 Points, Out of Scope for v1.0)

### DEV-17 (`S13`) · Due dates on tasks
- **Epic:** DEV-2 (`Task API`) | **Priority:** Low | **Story Points:** 3
- **Labels:** `INIT-taskboard`, `next-release`, `api`
- **Current State:** **Backlog**

**User Story**  
> As a **team member** I want **due dates** so that **urgent work stands out**.

**Acceptance Criteria**
1. **Given** a task with a past due date, **when** I open the board, **then** it is marked overdue and sorted first.

---

### DEV-18 (`S14`) · Drag and drop between columns
- **Epic:** DEV-3 (`Web UI`) | **Priority:** Low | **Story Points:** 3
- **Labels:** `INIT-taskboard`, `next-release`, `ui`
- **Current State:** **Backlog**

**User Story**  
> As a **team member** I want to **drag tasks** so that **moving them is quicker**.

**Acceptance Criteria**
1. **Given** a task, **when** I drag it to another column, **then** its status changes; the arrow buttons still work from the keyboard.

---

### DEV-19 (`S15`) · Empty and error states
- **Epic:** DEV-3 (`Web UI`) | **Priority:** Low | **Story Points:** 2
- **Labels:** `INIT-taskboard`, `next-release`, `ui`
- **Current State:** **Backlog**

**User Story**  
> As a **team member** I want **clear messages** so that **I know when something is wrong**.

**Acceptance Criteria**
1. **Given** an empty column, **when** I open the board, **then** it shows a short hint.
2. **Given** the API is down, **when** the board loads, **then** a banner says so.
