# Plugins and skills

Enabled for everyone who opens this repo (`.claude/settings.json`). All come from Anthropic's
two open-source marketplaces (plus ruflo) and were test-installed on 2026-12-09.

| Plugin | Marketplace | Why the agency uses it |
|---|---|---|
| document-skills | anthropics/skills | Create and edit Word, Excel, PowerPoint and PDF files for clients |
| example-skills | anthropics/skills | Skill creation, web artifacts, brand guidelines, MCP builder and more |
| feature-dev | claude-plugins-official | Guided feature development with explorer/architect/reviewer agents |
| code-review | claude-plugins-official | Pull-request code review |
| pr-review-toolkit | claude-plugins-official | Deeper PR checks: tests, comments, error handling, types |
| commit-commands | claude-plugins-official | Commit, push and PR shortcuts |
| security-guidance | claude-plugins-official | Warns about risky code patterns as agents write |
| frontend-design | claude-plugins-official | Better-looking, production-grade UI |
| skill-creator | claude-plugins-official | Build new agency skills |
| claude-md-management | claude-plugins-official | Keep CLAUDE.md accurate |
| context7 | claude-plugins-official | Up-to-date library documentation |
| playwright | claude-plugins-official | Drive a browser for testing and screenshots |
| superpowers | claude-plugins-official | Disciplined workflows: TDD, debugging, planning |
| ruflo-core | ruvnet/ruflo (owner-approved) | Swarm/agent orchestration MCP server — see `docs/RUFLO.md` |
| ruflo-swarm | ruvnet/ruflo (owner-approved) | Agent teams and swarm coordination |
| ruflo-console | ruvnet/ruflo (owner-approved) | Animated agency cockpit in Claude Code (`/ruflo`) |
| datadog | claude-plugins-official | Query DHB Stays traces, logs, metrics, dashboards and monitors (site **US5**). Set up once with `/ddsetup` → us5, then `/mcp` → sign in. See `products/dhb-stays-web/docs/DATADOG.md` |
| canva | claude-plugins-official | Social posts, flyers, brand kits, Canva video (`graphic-designer`, `motion-designer`) |
| figma | claude-plugins-official | Brand systems, UI, decks, motion, design-to-code |
| adobe-for-creativity | claude-plugins-official | Cut-outs, retouching, batch photo edits, PDFs from data, Adobe Stock |
| hyperframes | claude-plugins-official | Motion graphics in code: HTML + GSAP → MP4 (`/motion`) |
| miro | claude-plugins-official | Boards and diagrams for planning |
| notion | claude-plugins-official | Private notes and wikis for the four divisions |
| duckdb-skills | claude-plugins-official | Query any CSV/Excel/Parquet fast (archive indexes, inventory, journals) |
| hostinger | claude-plugins-official | Hosting, DNS and site checks for dhbstays.net |
| learn-with-coursera | claude-plugins-official | Course plans for `study-coach` |

## Optional — enable when a project needs them

These connect to services that need your login. Add them with `/plugin` when a project uses
the service (most have free student offers in the GitHub Student Developer Pack):
`mongodb` (useful once Atlas is live), `supabase`, `firebase`, `vercel`, `sentry`, `stripe`, `linear`,
`slack`, `github`, `airtable`, `box`, `dropbox`, `desktop-commander`.

## Rules

- Only enable plugins from these marketplaces (Anthropic's two, plus `ruvnet/ruflo` approved by the owner on 2026-12-09), or ones the owner has reviewed.
  Plugins and MCP servers run with your permissions.
- Every plugin adds to each session's context. Turn off what a project does not use:
  set it to `false` in `.claude/settings.local.json`.
