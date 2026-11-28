# Business case: Taskboard

| | |
|---|---|
| **Initiative** | INIT-taskboard: Lightweight team task tracking on a reusable delivery pipeline |
| **Sponsor** | Head of Engineering (sample) |
| **Author** | Sourabha, Project Manager |
| **Status** | Draft, for funding approval at Gate 1 |
| **Version** | 0.1, 28 Nov 2026 |

> All figures are illustrative assumptions for a sample project. Replace them with your own before using this in a real approval.

## 1. Problem

A 10-person team tracks its work in spreadsheets and chat threads. Status is hard to see, work gets dropped between people, and each person spends about 30 minutes a week chasing updates. There is also no standard way for the team to take a change from ticket to production, so each project rebuilds its own pipeline.

## 2. Objectives

1. Give the team one shared board showing what is to do, in progress and done.
2. Prove a reusable delivery pipeline (Jira → GitHub → CI → Cloud Run → Sentry) that later projects can copy.
3. Do both on free tiers, with no ongoing licence cost.

## 3. Options considered

| Option | Summary | One-time cost | Yearly cost | Verdict |
|---|---|---|---|---|
| A. Do nothing | Keep spreadsheets and chat | ₹0 | ~₹3.45 lakh in lost time | Rejected: problem persists |
| B. Buy a SaaS tracker | Off-the-shelf tool (assumed ₹600/user/month) | ~₹0.3 lakh setup | ₹0.72 lakh licences | Solves the board, not the pipeline |
| **C. Build Taskboard** | Small in-house app on the standard pipeline | ~₹4.5 lakh | ~₹0.2 lakh | **Recommended**: solves both |

## 4. Costs (Option C)

| Item | Basis | Amount |
|---|---|---|
| Developer | 240 h × ₹1,500/h | ₹3.60 lakh |
| PM / QA | 60 h × ₹1,500/h | ₹0.90 lakh |
| **One-time total** | | **₹4.50 lakh** |
| Cloud Run, Firestore, Sentry, GitHub, Jira | Free tiers; buffer for overage | ~₹0.20 lakh/year |

## 5. Benefits

| Benefit | Basis | Yearly value |
|---|---|---|
| Time saved on status chasing | 10 people × 0.5 h/week × 46 weeks × ₹1,500/h | ₹3.45 lakh |
| Reusable pipeline | Saves ~80 h setup on each later project (₹1.2 lakh); assume 2 projects/year | ₹2.40 lakh |
| **Total** | | **₹5.85 lakh/year** |

**Payback:** ₹4.50 lakh ÷ (₹5.85 − ₹0.20) lakh/year ≈ **10 months**.
Without the pipeline benefit, payback is about 17 months, so the pipeline reuse is what makes this worth doing.

## 6. Key risks

See the [risk register](04-risk-register.md). The top three: data loss before persistent storage lands (R1), free-tier limits being exceeded (R2), and low adoption by the team (R4).

## 7. Success measures

| KPI | Target | Measured by |
|---|---|---|
| Team using the board weekly | 8 of 10 people by week 4 after launch | Usage check in retro |
| Lead time, ticket to production | Under 3 days for a small story | Jira created → GitHub deploy dates |
| Change failure rate | Under 15% of deploys need a fix | Deploys vs. hotfix tickets |
| Production errors | No unresolved Sentry error older than 5 days | Sentry |

## 8. Recommendation and ask

Approve **Option C** with a one-time budget of **₹4.50 lakh** and a timeline of **30 Nov 2026 to 5 Feb 2027** (see the [project plan](03-project-plan.md)).

| Gate 1 decision | Name | Date |
|---|---|---|
| Approved / Rejected / Deferred | Sponsor | |
