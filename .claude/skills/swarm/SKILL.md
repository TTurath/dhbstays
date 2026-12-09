---
name: swarm
description: Run several agency agents in parallel on independent issues, then review and integrate their work. Use when a sprint has two or more issues that do not depend on each other.
argument-hint: "[issue numbers, or 'sprint' for all ready sprint:current issues]"
---
# Swarm: parallel agent execution

Work items: $ARGUMENTS

1. Load each issue (`gh issue view <n>`). Drop any that is blocked or depends on another item
   in this batch — those run after.
2. Group into waves: items in one wave must not touch the same files. Max 5 agents per wave.
3. For each item in the wave, start its owner agent **in the same message** so they run in
   parallel. Each prompt contains: the issue text, acceptance criteria, files it may touch,
   the branch name `agent/<issue>-<slug>`, and "run the tests and report results".
   Code-writing agents work in their own git worktree.
4. As results return, read each one. Send incomplete or failing work back to its agent once
   with the specific gap; if it fails again, mark the issue blocked and tell the owner.
5. For each finished branch run `code-reviewer`, and `qa-engineer` in parallel; add
   `security-auditor` when the change touches auth, payments, personal data or CI.
6. Fix rounds go back to the owner agent. Only branches with APPROVE + PASS go to `/ship`.
7. Report a table: issue, agent, branch, review, QA, status — then the next wave.
