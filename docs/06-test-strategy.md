# Test strategy: Taskboard

## Test levels

| Level | What | Tool | When | Owner | Pass criteria |
|---|---|---|---|---|---|
| Static checks | Lint, formatting, common security issues | ruff (`S` rules) | Every PR (CI) | Developer | No errors |
| Unit / API | Each endpoint, validation, 404s, status filter | pytest + FastAPI TestClient | Every PR (CI) | Developer | All pass; coverage at least 80% |
| Container | Image builds, starts, answers `/healthz` | Docker in CI | Every PR (CI) | Developer | Health check passes within 20 s |
| Staging | Feature checks on the staging service (before it exists in DEV Sprint 3: on the internal-only production service) | Manual, against acceptance criteria | Each story before Done | QA | Every acceptance criterion met |
| Smoke | `/healthz` after each deploy | Deploy workflow | Every deploy | Automatic | 200 OK; else roll back |
| UAT | Real tasks by real users | Manual, scripted scenarios below | 13–15 Jan | Product Owner + team | Sign-off on all scenarios |
| Non-functional | Response time, security headers, accessibility basics | Browser dev tools, Lighthouse | Once in DEV Sprint 3 | QA | Page loads under 2 s; no critical accessibility issues |

## UAT scenarios

1. Add three tasks; they appear in **To do** in the order added.
2. Move a task to **In progress**, then **Done**; it shows in the right column after a page refresh.
3. Delete a task; it is gone after refresh.
4. Try to add an empty task; nothing is added.
5. Deploy a new version; existing tasks are still there (needs the Firestore story).
6. Open the board on a phone; columns stack and buttons can be tapped.

## Defects

| Severity | Meaning | Fix by |
|---|---|---|
| Sev 1 | Board down or data lost | Immediately; blocks release |
| Sev 2 | A main feature broken, no workaround | Before release |
| Sev 3 | Feature broken, workaround exists | Next sprint |
| Sev 4 | Cosmetic | Backlog |

Defects are Jira **Bugs** in project `DEV`, labelled `INIT-taskboard`, and linked to the story they affect. Sentry errors are raised as Bugs from Sentry's Jira integration.

## Entry and exit criteria for UAT

- **Entry:** DEV Sprint 3 stories Done, staging deployed, no open Sev 1/2 bugs.
- **Exit:** all six scenarios pass, Product Owner signs off, no open Sev 1/2 bugs.
