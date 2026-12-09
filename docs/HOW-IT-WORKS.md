# How the agency works

STRAK is built only from Claude Code's own building blocks, so it runs on a normal
Claude Pro/Max subscription with no servers to host and no extra framework to trust.

```
                 Owner (you)
                     │  request / issue / @claude
                     ▼
            ┌──────────────────┐   reads CLAUDE.md + agency.json
            │  Agency Director │   (the main Claude Code session)
            └────────┬─────────┘
     workflows:      │  /kickoff /plan-sprint /swarm /ship /standup /client-update
     .claude/skills  ▼
   ┌──────────┬──────────┬───────────┬──────────┐   16 agents in .claude/agents
   │leadership│engineering│  quality  │  growth  │   each: own prompt, tools, model
   └──────────┴──────────┴───────────┴──────────┘   coders run in git worktrees
                     │
                     ▼
     GitHub: issues = tasks · branches · PRs · Actions (@claude, weekly standup)
```

| Piece | Claude Code feature | Where |
|---|---|---|
| Agents with roles, tools and models | Subagents | `.claude/agents/*.md` |
| Parallel "swarm" of agents | Background subagents + `isolation: worktree` | `/swarm` skill |
| Agency memory that learns | Subagent `memory: project` (PM, architect) | `.claude/agent-memory/` |
| Repeatable workflows | Skills (slash commands) | `.claude/skills/*/SKILL.md` |
| Open-source skills and tools | Plugin marketplaces | `.claude/settings.json`, `docs/PLUGINS.md` |
| Guardrails | Permission allow/ask/deny rules | `.claude/settings.json` |
| Runs without you | claude-code-action on GitHub | `.github/workflows/` |
| Task board | GitHub Issues + labels | `.github/ISSUE_TEMPLATE/` |

## Compared with ruflo (claude-flow)

[ruflo](https://github.com/ruvnet/ruflo) is a large open-source orchestration layer for Claude
Code (swarms, vector memory, an MCP server with many tools). STRAK takes the same idea — a team
of specialised agents coordinated by an orchestrator — but keeps it small:

| | STRAK | ruflo |
|---|---|---|
| Install | Clone the repo, run `scripts/setup.sh` | npm CLI + plugin marketplace + MCP server |
| Parts you must trust | Your own markdown files + Anthropic plugins | A large third-party codebase that runs with your permissions |
| Orchestration | Claude Code subagents, worktrees, skills | Its own swarm engine and MCP tools |
| Memory | Subagent project memory + files in `projects/` | Its own vector/learning memory |
| Best for | A small agency shipping client projects | Large experimental multi-agent setups |

You can add ruflo later if you outgrow this: `/plugin marketplace add ruvnet/ruflo`. Read its
code first; its own README warns that its mods are not sandboxed.

## A day in the agency

1. Sunday 08:17 Cairo time, the **Weekly Standup** workflow posts a report issue.
2. You open a **New project request** issue and add the `agency` label.
3. The Director runs `/kickoff`: the strategist writes the brief, the researcher checks
   competitors, the architect writes the plan, the PM opens issues.
4. You answer the open questions in the issue.
5. `/plan-sprint`, then `/swarm sprint`: engineers work in parallel on their own branches,
   reviewer and QA check each one, `/ship` opens the PRs.
6. You review and merge. `/client-update` drafts the client email for you to send.
