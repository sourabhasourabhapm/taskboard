# Working on Taskboard

Every change starts as a Jira ticket in the `DEV` project and carries its key all the way to production.

## Naming

| Thing        | Format                          | Example                              |
|--------------|---------------------------------|--------------------------------------|
| Branch       | `DEV-<n>-short-words`           | `DEV-12-due-dates`                   |
| Commit       | `DEV-<n> What changed`          | `DEV-12 Add due_date to the API`     |
| PR title     | `DEV-<n>: Summary` (enforced)   | `DEV-12: Due dates on tasks`         |

Jira smart commits work too: `DEV-12 #comment Ready for review` or `DEV-12 #done`.

## Before you open a PR

```bash
make format   # fix style
make lint
make test     # coverage must stay at 80% or above
```

## Review and merge

- `main` is protected: changes land through PRs only, and `test`, `docker` and the Jira-key `check` must pass.
- Squash-merge, keeping the `DEV-<n>:` title.
- Merging to `main` deploys to production. Watch the Deploy run and Sentry for a few minutes after.

## Bugs

Report bugs in Jira (type *Bug*, project `DEV`), not GitHub issues. From Sentry, use **Create Jira issue** on the error.

## Secrets

Never commit keys or `.env` files. Production secrets live in Google Secret Manager; GitHub uses Workload Identity Federation, so there are no cloud keys in the repo or in GitHub secrets.
