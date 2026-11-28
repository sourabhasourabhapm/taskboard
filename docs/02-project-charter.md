# Project charter: Taskboard

| | |
|---|---|
| **Initiative** | INIT-taskboard |
| **Business case** | [01-business-case.md](01-business-case.md), approved at Gate 1 |
| **Sponsor** | Head of Engineering (sample) |
| **Project manager / Scrum Master** | Sourabha |
| **Dates** | 30 Nov 2026 to 5 Feb 2027 |
| **Budget** | ₹4.50 lakh one-time; ~₹0.20 lakh/year to run |

## Purpose

Deliver a shared task board for the team and, in doing so, set up the standard delivery pipeline that later projects will reuse.

## Scope

**In scope**
- Task API: create, update, move and delete tasks; filter by status; persistent storage.
- Web board with To do / In progress / Done columns.
- Jira project, GitHub repo, CI checks, automatic deploy to Google Cloud Run, staging environment.
- Monitoring: Sentry error tracking and an uptime alert.

**Out of scope (this release)**
- User accounts and sign-in, per-user boards, mobile apps, integrations with other tools.
- Due dates, drag and drop, and empty/error states. These stay in the backlog for a later release.

## Deliverables

| # | Deliverable | Jira Feature (Epic) |
|---|---|---|
| D1 | Repo, CI and team workflow | Project foundation |
| D2 | Task API with persistent storage | Task API |
| D3 | Web board | Web UI |
| D4 | Production on Cloud Run with monitoring | Deploy and operate |

## Milestones

| Milestone | Target date | Gate |
|---|---|---|
| Charter approved | 30 Nov 2026 | Gate 2 |
| DEV Sprint 1 done: pipeline live | 4 Dec 2026 | |
| DEV Sprint 2 done: MVP on Cloud Run | 18 Dec 2026 | |
| DEV Sprint 3 done: production-ready | 15 Jan 2027 | |
| Go-live | 18 Jan 2027 | Gate 3: Go/No-Go |
| Hypercare ends | 29 Jan 2027 | |
| Project closed | 5 Feb 2027 | Gate 4: Closure |

## Stakeholders and RACI

R = Responsible, A = Accountable, C = Consulted, I = Informed

| Activity | Sponsor | PM / SM | Product Owner | Developer | QA | Team (users) |
|---|---|---|---|---|---|---|
| Business case and funding | A | R | C | I | I | I |
| Backlog and priorities | I | C | A/R | C | C | C |
| Sprint planning and delivery | I | A | C | R | R | I |
| Code and code review | | I | I | A/R | C | |
| Testing and UAT | I | A | C | C | R | R (UAT) |
| Go/No-Go decision | A | R | C | C | C | I |
| Production support (hypercare) | I | A | I | R | C | I |
| Benefits review and closure | A | R | C | I | I | C |

## Constraints and assumptions

- Free tiers only: Jira Free (no Initiative level, so the Initiative is this charter plus the `INIT-taskboard` label), GitHub, Google Cloud free usage, Sentry free.
- One developer, full-time through the sprints and part-time in hypercare (about 240 hours), with PM and QA part-time (about 60 hours).
- Two-week sprints, with a short DEV Sprint 1 for setup and a break from 19 Dec to 3 Jan.

## Approval

| Gate 2 decision | Name | Date |
|---|---|---|
| Charter approved | Sponsor | |
