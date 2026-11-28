# Project plan: Taskboard

Hybrid delivery: stage gates for governance, two-week Scrum sprints for build.
Dates: 30 Nov 2026 to 5 Feb 2027.

## Phases and gates

| Phase | Dates | Outputs | Exit gate |
|---|---|---|---|
| 1. Business case | done by 30 Nov | [Business case](01-business-case.md) | **Gate 1**: funding approved |
| 2. Initiation | 30 Nov | [Charter](02-project-charter.md), RACI, KPIs | **Gate 2**: charter approved |
| 3. Planning | 30 Nov – 2 Dec | This plan, [risk register](04-risk-register.md), [ADR-001](05-adr-001-architecture.md), [test strategy](06-test-strategy.md), backlog in Jira | Backlog meets [Definition of Ready](07-definition-of-ready-and-done.md) |
| 4. Build and test | DEV Sprint 1 – DEV Sprint 3 | Working software every sprint | Every story meets Definition of Done |
| 5. Release | 15 – 18 Jan | UAT sign-off, [release checklist](08-release-checklist.md), change request | **Gate 3**: Go/No-Go |
| 6. Hypercare | 18 – 29 Jan | Daily Sentry and uptime review, bug fixes | Stable: no open Sev 1/2 bugs |
| 7. Closure | 1 – 5 Feb | KPI review against business case, retrospective, lessons learned | **Gate 4**: sponsor closes project |

## Sprint plan

Velocity assumption: about 10 points per two-week sprint for one developer. DEV Sprint 3 is planned at 14 because two of its stories are mainly configuration.

| Sprint | Dates | Goal | Stories | Points |
|---|---|---|---|---|
| **DEV Sprint 1** | 28 Nov – 4 Dec | Pipeline live: every merge is tested | Create GitHub repo and protect main · CI on every PR · Link Jira and GitHub · Google Cloud project setup | 6 |
| **DEV Sprint 2** | 7 – 18 Dec | MVP board running on Cloud Run | CRUD endpoints · Filter by status · Three-column board · Auto-deploy main to Cloud Run | 10 |
| *Break* | 19 Dec – 3 Jan | | | |
| **DEV Sprint 3** | 4 – 15 Jan | Production-ready: data persists, problems are seen | Persist tasks in Firestore · Staging environment · Sentry error tracking · Uptime check and alert | 14 |
| **Backlog** (next release) | | | Due dates · Drag and drop · Empty and error states | 8 |
| **Total** | | | 15 stories | 38 (30 in this release) |

## Ceremonies

| Ceremony | When | Length |
|---|---|---|
| Sprint planning | First Monday of the sprint | 1 h |
| Daily stand-up | Every working day | 15 min |
| Backlog refinement | Mid-sprint Wednesday | 45 min |
| Sprint review (demo) | Last Friday | 30 min |
| Retrospective | Last Friday, after the review | 30 min |

## Jira setup (Free tier)

Jira Free stops at Epic, so:

| Enterprise level | In Jira Free |
|---|---|
| Initiative | The [charter](02-project-charter.md) page in Confluence, plus the label `INIT-taskboard` on every work item |
| Feature | **Epic** (4: Project foundation, Task API, Web UI, Deploy and operate) |
| Story | Story, with acceptance criteria in the description |
| Task | Sub-task |

Board columns: **To Do → In Progress → In Review → In QA → Done**.
Filter for the whole initiative: `labels = INIT-taskboard ORDER BY rank`.

## Reporting

- **Weekly status** (Friday): RAG status, progress against milestones, top risks, decisions needed.
- **Sprint report** after each review: committed vs. done points, burndown, carry-over.
- **Release report** at Gate 3: scope delivered, test results, known issues, rollback plan.
