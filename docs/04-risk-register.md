# Risk register: Taskboard

Score = Likelihood (1–3) × Impact (1–3). Review weekly; anything scoring 6 or more goes in the weekly status report.

| ID | Risk | L | I | Score | Response | Owner | Status |
|---|---|---|---|---|---|---|---|
| R1 | Tasks are lost on each deploy until storage is persistent (SQLite inside the container) | 3 | 3 | **9** | Mitigate: Firestore story in DEV Sprint 3 is a go-live blocker; keep the app internal-only until then | Developer | Open |
| R2 | Free-tier limits exceeded (Cloud Run, Firestore, Sentry) | 1 | 2 | 2 | Mitigate: cap Cloud Run at one instance; set a Google Cloud budget alert at ₹1,000/month | PM | Open |
| R3 | Developer unavailable for part of a sprint | 2 | 2 | 4 | Accept: small, documented codebase; re-plan scope at sprint planning | PM | Open |
| R4 | Team keeps using spreadsheets after launch | 2 | 3 | **6** | Mitigate: demo at each sprint review; PO migrates live work on go-live day; track weekly usage | Product Owner | Open |
| R5 | Public URL has no sign-in; anyone with the link can edit | 2 | 2 | 4 | Mitigate: share the link internally only; user accounts planned for a later release | Product Owner | Open |
| R6 | Cloud credentials leak from the repo or CI | 1 | 3 | 3 | Avoid: Workload Identity Federation (no keys stored); secrets in Secret Manager; `.gitignore` blocks key files | Developer | Closed by design |
| R7 | A bad deploy breaks production | 2 | 2 | 4 | Mitigate: CI gates, staging environment, smoke test after deploy, rollback in one command | Developer | Open |
| R8 | Holiday break (19 Dec – 3 Jan) slips DEV Sprint 3 | 2 | 2 | 4 | Accept: one-week buffer between hypercare end and closure | PM | Open |
