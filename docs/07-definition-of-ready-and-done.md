# Definition of Ready and Definition of Done

## Definition of Ready (a story can enter a sprint when…)

- [ ] It has a clear title and a "so that" reason.
- [ ] Acceptance criteria are written (Given / When / Then).
- [ ] It sits under a Feature (Epic) and carries the `INIT-taskboard` label.
- [ ] It is estimated in story points, 5 or fewer (otherwise split it).
- [ ] Dependencies are known and not blocking.
- [ ] The Product Owner has agreed it.

## Definition of Done (a story is Done when…)

- [ ] Code is on `main` through a PR whose title starts with the Jira key.
- [ ] CI is green: lint, tests (coverage at least 80%), Docker build and health check.
- [ ] At least one reviewer approved the PR (self-review checklist if working solo).
- [ ] New behaviour has tests.
- [ ] Every acceptance criterion was checked on staging.
- [ ] Docs updated if behaviour, setup or configuration changed.
- [ ] No new Sentry errors in the hour after deploy.
- [ ] The Jira ticket is in **Done** with the PR and deployment linked.

## Definition of Done for the release

- [ ] All in-scope stories meet the story Definition of Done.
- [ ] UAT signed off.
- [ ] No open Sev 1 or Sev 2 bugs.
- [ ] Release checklist complete and Go/No-Go approved.
