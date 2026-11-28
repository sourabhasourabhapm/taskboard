# Release checklist and Go/No-Go: Taskboard v1.0

**Planned go-live:** Monday 18 Jan 2027, 11:00 IST
**Change type:** Normal change (new service, low risk, easy to roll back)

## 1. Change request

| Field | Value |
|---|---|
| Summary | First production release of Taskboard v1.0 on Cloud Run |
| Reason | Delivers INIT-taskboard (see business case) |
| Impact | New internal service; no existing system changes |
| Risk | Low: one service, smoke-tested, one-command rollback |
| Window | 18 Jan 2027, 11:00–12:00 IST |
| Rollback | See section 4; under 5 minutes |
| Approver | Sponsor |

## 2. Go/No-Go (meeting on Friday 15 Jan)

| Check | Owner | Go? |
|---|---|---|
| All in-scope stories Done | PM | ☐ |
| UAT signed off | Product Owner | ☐ |
| No open Sev 1/2 bugs | QA | ☐ |
| Staging matches the release candidate | Developer | ☐ |
| Firestore storage live; data survives a redeploy (UAT scenario 5) | Developer | ☐ |
| Sentry and the uptime alert are on and send to the right people | Developer | ☐ |
| Rollback tested on staging | Developer | ☐ |
| Users told about the launch | Product Owner | ☐ |

**Decision:** ☐ Go ☐ No-Go — signed by Sponsor, date ______

## 3. Release steps

1. Tag the release: `git tag v1.0.0 && git push origin v1.0.0`
2. Merge the release PR to `main`. The Deploy workflow builds, deploys and smoke-tests.
3. Open the service URL and run UAT scenarios 1–3.
4. Watch Sentry and the Cloud Run logs for 30 minutes.
5. Publish release notes in Confluence. Move the release tickets to Done.

## 4. Rollback

Send all traffic back to the previous revision:

```bash
gcloud run revisions list --service taskboard --region asia-south1
gcloud run services update-traffic taskboard --region asia-south1 \
  --to-revisions <PREVIOUS_REVISION>=100
```

Then open a Sev 1 bug in Jira and run a short incident review.

## 5. Hypercare (18 – 29 Jan)

- Daily: review Sentry, uptime and new bugs (15 min).
- Sev 1/2 bugs fixed the same day.
- Exit when there have been 5 working days without a Sev 1/2 bug.
