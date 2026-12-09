---
name: client-update
description: Draft a client progress update for one project in Arabic and English. Use for weekly client emails or before client meetings.
argument-hint: "[project slug]"
---
# Client update

Project: $ARGUMENTS

1. Read `projects/<slug>/brief.md` and `status.md`, and the PRs merged and issues closed since
   the last update in `projects/<slug>/updates/`.
2. Ask `client-success` to draft the update: shipped, next, what we need from the client (with
   dates), risks — Arabic first, then English.
3. Check every claim against the data. Remove anything not backed by a merged PR or a closed issue.
4. Save it as `projects/<slug>/updates/YYYY-MM-DD.md`.
5. Show the draft to the owner. Do not send it anywhere.
