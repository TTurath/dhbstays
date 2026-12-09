---
name: plan-sprint
description: Plan the next sprint for a project — picks issues from the backlog, sizes them, checks dependencies and assigns owner agents. Use at the start of each week or when the backlog changes.
argument-hint: "[project slug] [days, default 5]"
---
# Sprint planning

Project and length: $ARGUMENTS

1. Read `projects/<slug>/plan.md`, `status.md` and the open issues (`gh issue list`).
2. Ask `project-manager` to propose a sprint that fits the length (S≈2h, M≈half day, L≈1 day of
   agent work plus review), ordered by dependency and value. Blocked items stay out.
3. Check the proposal yourself: every item has an owner agent, acceptance criteria, and no two
   parallel items edit the same files.
4. Label the chosen issues `sprint:current` and update `status.md`.
5. Report the sprint as a table: issue, owner agent, size, depends on — and which items can
   run in parallel with `/swarm`.
