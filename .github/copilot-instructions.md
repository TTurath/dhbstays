# Instructions for GitHub Copilot in this repository

This repo is the STRAK agency run on Claude Code (see `CLAUDE.md`, `agency.json`, `docs/BRAIN.md`).
Copilot works here as a second engineer and reviewer next to the Claude agents.

## When reviewing pull requests
- Check the PR against `CLAUDE.md` safety rules first: no secrets, no personal data (guest, member,
  student or trading-account data), nothing that sends email, posts publicly, trades or changes
  production data without the owner's OK.
- Agents in `.claude/agents/*.md` need frontmatter `name` (matching the file), a `description` that
  says when to use them, and a system prompt; skills in `.claude/skills/<name>/SKILL.md` need `name`
  and `description`. `node scripts/validate.mjs` must pass.
- Flag workflows that put `${{ github.event.* }}` text straight into `run:` shell lines (injection).
- Keep comments short and concrete: file, line, what breaks, the fix.

## When assigned an issue (Copilot coding agent)
- One concern per PR; branch from `main`; never push to `main` or merge.
- Run `node scripts/validate.mjs` and `node --test scripts/*.test.mjs`; for
  `products/dhb-stays-web` run `npm ci && npm test` inside it.
- Client-facing text is Egyptian Arabic first (RTL-aware), English where needed. Code, commits and
  identifiers are English. Timezone `Africa/Cairo`, currency `EGP`.
- Never touch dhbstays.net, Kwentra, SiteMinder, Datadog or any live system from a PR.
