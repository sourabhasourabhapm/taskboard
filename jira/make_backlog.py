"""Writes jira/backlog.csv: the Taskboard backlog for Jira Free, ready to import.

Jira Free stops at Epic, so:
  Initiative -> the charter page in Confluence + label INIT-taskboard on every item
  Feature    -> Epic
  Story      -> Story (acceptance criteria in the description)

Run:  python jira/make_backlog.py
Import: Jira -> your project -> ... -> Import work items (CSV), or
        Settings -> System -> External system import -> CSV.
Map: Issue Id -> Issue ID, Parent Id -> Parent ID, Issue Type, Summary,
     Description, Priority, Labels (multiple, space-separated), Story Points.
"""

import csv
from pathlib import Path

INITIATIVE = "INIT-taskboard"

# Features (Epics): id, summary, description
FEATURES = [
    ("F1", "Project foundation", "Repo, CI, Jira links and team workflow."),
    ("F2", "Task API", "REST API for creating, moving and storing tasks."),
    ("F3", "Web UI", "Board view in the browser."),
    ("F4", "Deploy and operate", "Google Cloud Run, staging, monitoring and alerts."),
]

# Stories: feature, sprint, summary, user story, acceptance criteria, priority, labels, points
STORIES = [
    (
        "F1",
        "sprint-1",
        "Create GitHub repo and protect main",
        "As a developer I want a protected main branch so that only reviewed, tested code ships.",
        [
            "Given the repo exists, when I push directly to main, then GitHub refuses it",
            "Given a PR, when CI or the Jira-key check fails, then it cannot be merged",
        ],
        "Highest",
        "setup",
        1,
    ),
    (
        "F1",
        "sprint-1",
        "CI: lint, test and build on every PR",
        "As a developer I want automatic checks on every PR so that mistakes are caught early.",
        [
            "Given a PR, when it opens, then ruff, pytest (80% coverage gate) and a "
            "Docker health check run",
            "Given any check fails, when I open the PR, then the failure is shown with logs",
        ],
        "Highest",
        "ci",
        2,
    ),
    (
        "F1",
        "sprint-1",
        "Link Jira and GitHub",
        "As a PM I want code activity on Jira tickets so that I can see progress without asking.",
        [
            "Given a branch, commit or PR with a DEV key, when it is pushed, then it shows "
            "on that Jira ticket",
            "Given a deploy of that commit, when it finishes, then the ticket shows the deployment",
        ],
        "High",
        "setup",
        1,
    ),
    (
        "F4",
        "sprint-1",
        "Google Cloud project setup",
        "As a developer I want GitHub to deploy without stored keys "
        "so that no credential can leak.",
        [
            "Given infra/gcp-setup.sh has run, when the Deploy workflow runs, then it signs in "
            "through Workload Identity Federation",
            "Given the project, when I list service-account keys, then none exist",
        ],
        "Highest",
        "gcp setup",
        2,
    ),
    (
        "F2",
        "sprint-2",
        "CRUD endpoints for tasks",
        "As a team member I want to add, change and delete tasks so that the board stays current.",
        [
            "Given a title, when I POST /api/tasks, then a task is created in 'todo' (201)",
            "Given an empty title, when I POST, then I get 422 and nothing is created",
            "Given a missing id, when I GET, PATCH or DELETE it, then I get 404",
        ],
        "Highest",
        "api",
        3,
    ),
    (
        "F2",
        "sprint-2",
        "Filter tasks by status",
        "As a team member I want to list only done tasks so that I can see what finished.",
        [
            "Given tasks in several statuses, when I GET /api/tasks?status=done, then only done "
            "tasks return"
        ],
        "Medium",
        "api",
        1,
    ),
    (
        "F3",
        "sprint-2",
        "Three-column board",
        "As a team member I want To do / In progress / Done columns so that status is visible at "
        "a glance.",
        [
            "Given tasks, when I open the board, then each is in its status column",
            "Given a task, when I press the arrows, then it moves one column "
            "and stays after refresh",
            "Given a phone screen, when I open the board, then the columns stack",
        ],
        "Highest",
        "ui",
        3,
    ),
    (
        "F4",
        "sprint-2",
        "Auto-deploy main to Cloud Run",
        "As a developer I want main deployed automatically so that releases are routine.",
        [
            "Given CI passed on main, when the Deploy workflow runs, then the new image is live",
            "Given the deploy, when /healthz does not answer 200, then the run fails",
        ],
        "Highest",
        "gcp cd",
        3,
    ),
    (
        "F2",
        "sprint-3",
        "Persist tasks in Firestore",
        "As a team member I want my tasks kept across deploys so that nothing is lost.",
        [
            "Given tasks exist, when a new version deploys, then all tasks are still there",
            "Given the runtime service account, when I check its roles, then it has only "
            "roles/datastore.user",
        ],
        "Highest",
        "api gcp go-live-blocker",
        5,
    ),
    (
        "F4",
        "sprint-3",
        "Staging environment",
        "As QA I want a staging service so that I can test before production.",
        [
            "Given a merge to main, when CI passes, then staging deploys first",
            "Given staging is healthy, when production deploys, then it uses the same image",
        ],
        "High",
        "gcp cd",
        5,
    ),
    (
        "F4",
        "sprint-3",
        "Sentry error tracking",
        "As a developer I want errors reported with the release so that I can fix them fast.",
        [
            "Given SENTRY_DSN is stored, when the app raises an error, then it appears in Sentry "
            "tagged with the git SHA",
            "Given a Sentry error, when I choose Create Jira issue, then a DEV bug is created",
        ],
        "High",
        "monitoring",
        2,
    ),
    (
        "F4",
        "sprint-3",
        "Uptime check and alert",
        "As the PM I want to know when the board is down so that we can act before users notice.",
        [
            "Given /healthz fails for 5 minutes, when the uptime check runs, then an email alert "
            "is sent"
        ],
        "High",
        "monitoring gcp",
        2,
    ),
    (
        "F2",
        "next-release",
        "Due dates on tasks",
        "As a team member I want due dates so that urgent work stands out.",
        [
            "Given a task with a past due date, when I open the board, then it is marked overdue "
            "and sorted first"
        ],
        "Low",
        "api",
        3,
    ),
    (
        "F3",
        "next-release",
        "Drag and drop between columns",
        "As a team member I want to drag tasks so that moving them is quicker.",
        [
            "Given a task, when I drag it to another column, then its status changes; the arrow "
            "buttons still work from the keyboard"
        ],
        "Low",
        "ui",
        3,
    ),
    (
        "F3",
        "next-release",
        "Empty and error states",
        "As a team member I want clear messages so that I know when something is wrong.",
        [
            "Given an empty column, when I open the board, then it shows a short hint",
            "Given the API is down, when the board loads, then a banner says so",
        ],
        "Low",
        "ui",
        2,
    ),
]


def description(user_story: str, criteria: list[str]) -> str:
    lines = [user_story, "", "Acceptance criteria:"]
    lines += [f"- {c}" for c in criteria]
    lines += ["", f"Initiative: {INITIATIVE} (see the Taskboard charter in Confluence)"]
    return "\n".join(lines)


def main() -> None:
    out = Path(__file__).with_name("backlog.csv")
    header = [
        "Issue Id",
        "Parent Id",
        "Issue Type",
        "Summary",
        "Description",
        "Priority",
        "Labels",
        "Story Points",
    ]
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for fid, summary, desc in FEATURES:
            w.writerow(
                [
                    fid,
                    "",
                    "Epic",
                    summary,
                    f"{desc}\n\nInitiative: {INITIATIVE}",
                    "High",
                    f"{INITIATIVE} feature",
                    "",
                ]
            )
        for n, (parent, sprint, summary, story, ac, prio, labels, pts) in enumerate(
            STORIES, start=1
        ):
            w.writerow(
                [
                    f"S{n}",
                    parent,
                    "Story",
                    summary,
                    description(story, ac),
                    prio,
                    f"{INITIATIVE} {sprint} {labels}",
                    pts,
                ]
            )
    total = sum(s[7] for s in STORIES)
    in_release = sum(s[7] for s in STORIES if s[1] != "next-release")
    print(
        f"Wrote {out}: {len(FEATURES)} features, {len(STORIES)} stories, "
        f"{total} points ({in_release} in this release)"
    )
    for sprint in ("sprint-1", "sprint-2", "sprint-3", "next-release"):
        pts = sum(s[7] for s in STORIES if s[1] == sprint)
        print(f"  {sprint}: {pts} points")


if __name__ == "__main__":
    main()
