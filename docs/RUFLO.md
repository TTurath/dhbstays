# ruflo — agent swarms and the animated console

[ruflo](https://github.com/ruvnet/ruflo) (MIT, by rUv; formerly Claude Flow) is an agent meta-harness
for Claude Code. The STRAK agency uses it as an **add-on**: our own agents, skills and safety rules in
`CLAUDE.md` stay in charge; ruflo adds swarm coordination, shared memory and a visual cockpit.

## What is enabled (`.claude/settings.json`)

| Plugin | Gives you |
|---|---|
| `ruflo-core@ruflo` | ruflo MCP server (~400 tools: agents, swarms, tasks, memory, workflows), core commands |
| `ruflo-swarm@ruflo` | Agent teams, swarm coordination, Monitor streams, worktree isolation |
| `ruflo-console@ruflo` | The animated cockpit inside Claude Code — overview, swarm graph, missions — opened with `/ruflo` |

Marketplace: `ruvnet/ruflo` (pulled from GitHub automatically by Claude Code — nothing is copied into this repo).
Tested here: all three install, and the ruflo MCP server (v3.85.1) starts and lists its tools.

We use the **plugin route, not `npx ruflo init`**: init writes its own `CLAUDE.md`, 98 agents, hooks and a
daemon into the repo, which would overwrite the agency's rules. If you ever want the full install, run it on
a separate branch first.

## Use it

In Claude Code, inside this repo:

```text
/ruflo                         # open the animated console (overview, swarm, missions)
Use a ruflo swarm with our STRAK agents to work through the open issues labelled task. Show progress in the console.
```

In any terminal (no Claude Code needed) — the animated TUI with its Orbital globe and Swarm graph:

```bash
npx ruflo@latest tui
```

The web version of the agency floor is `hq/index.html` (animated bots + live GitHub tasks).

## Cautions
- `ruflo-console` is "early access" and runs as a Claude Code mod with your permissions; ruflo-core adds
  many tools to each session. Turn a plugin off in `.claude/settings.local.json` if a session feels slow.
- `/plugin configure ruflo-console@ruflo` has optional settings (theme, etc.); defaults work.
- ruflo's own cloud services (ruOS, Cognitum, federation) are **not** enabled; they would send data off
  this machine. Ask the owner before enabling any of them.
