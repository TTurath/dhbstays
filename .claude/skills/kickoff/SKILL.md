---
name: kickoff
description: Start a new agency project from an idea — writes the brief and plan from the project template and opens the first GitHub issues. Use when the owner brings a new client, product or idea.
argument-hint: "[project idea or client request]"
---
# Project kickoff

Request: $ARGUMENTS

1. Pick a short kebab-case slug for the project. If `projects/<slug>/` exists, stop and ask.
2. Copy `projects/_template/` to `projects/<slug>/`.
3. In parallel:
   - `product-strategist`: write `brief.md` from the request (users, problem, MVP stories,
     out of scope, metrics, open questions).
   - `researcher`: existing tools/competitors and anything legal or pricing-related.
4. When both return, give the brief and research to `software-architect` for
   `plan.md` (architecture, data model, milestones) and the first ADR.
5. Show the owner the brief's open questions. Do not invent answers to them.
6. `project-manager`: create the milestone-1 issues on GitHub (owner agent, size,
   acceptance criteria) and fill `status.md`.
7. Report: links to the files and issues, the open questions, and the recommended first step.
