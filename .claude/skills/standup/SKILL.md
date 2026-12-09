---
name: standup
description: Daily or weekly agency status report across all projects — what shipped, what is in progress, what is blocked, what needs the owner. Use for standups and Monday/Sunday planning.
argument-hint: "[since, e.g. '1 day' or '7 days']"
---
# Standup report

Period: $ARGUMENTS (if empty: the last 1 day)

Gather, in parallel:
- Merged PRs and closed issues in the period (`gh pr list --state merged`, `gh issue list --state closed`, filter by date).
- Open PRs and their review state; issues labeled `sprint:current`.
- Each `projects/*/status.md`.
- Failed workflow runs (`gh run list --status failure`).

Write the report (Arabic summary first, then English details):
1. Shipped — with links.
2. In progress — owner agent and what is left.
3. Blocked — by what, and who can unblock.
4. Needs the owner — decisions, credentials, approvals. Keep this list short and specific.
5. Next — top three priorities.

Base every line on the data you gathered; mark anything you could not check.
