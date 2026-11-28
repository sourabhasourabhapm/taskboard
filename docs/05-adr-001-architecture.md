# ADR-001: Application architecture and hosting

| | |
|---|---|
| **Status** | Accepted |
| **Date** | 2 Dec 2026 |
| **Deciders** | Developer, PM, Product Owner |

## Context

We need a small web app (API plus a board UI) that one developer can build in three sprints, that runs on free tiers, and whose pipeline later projects can copy.

## Decision

| Concern | Choice | Why |
|---|---|---|
| Language and framework | Python 3.12, FastAPI | Quick to build, typed request validation, automatic API docs at `/docs` |
| UI | One static HTML page, no framework | Nothing to build or bundle; enough for three columns |
| Hosting | Google Cloud Run (container) | Scales to zero, free tier covers a team tool, deploys from a container image |
| Storage | SQLite now, **Firestore** from DEV Sprint 3 | SQLite keeps DEV Sprint 2 simple; Firestore is serverless, free-tier, and survives deploys |
| Images | Artifact Registry | Same project and region as Cloud Run |
| CI/CD | GitHub Actions | Sits next to the code; free for this volume |
| Cloud auth from CI | Workload Identity Federation | No long-lived keys to leak or rotate |
| Monitoring | Sentry, plus a Cloud Monitoring uptime check | Free tiers; Sentry links errors to releases and to Jira |

## Options rejected

- **Compute Engine VM:** always on (costs money), needs patching.
- **App Engine:** fine, but less portable than a plain container.
- **Cloud SQL:** no free tier, too much for this data.
- **Service-account JSON key in GitHub secrets:** a long-lived credential that can leak.

## Consequences

- Until the Firestore story ships, tasks reset on every deploy (risk R1). This blocks go-live.
- The storage layer sits behind `TaskStore`, so swapping SQLite for Firestore touches one file.
- Cloud Run is capped at one instance while SQLite is in use, so every user sees the same data.
