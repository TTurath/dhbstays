# The 6-month Claude plan for open-source maintainers

Anthropic's **Claude for Open Source** program gives eligible maintainers a free
**6-month Claude Max 20x** subscription (capped at 10,000 recipients).
Terms: https://www.anthropic.com/claude-for-oss-terms ·
Apply: https://claude.com/contact-sales/claude-for-oss

## Eligibility (as reported publicly — check the official page)

- Primary maintainer or core team member of a **public** repo with **5,000+ GitHub stars**
  or **1M+ monthly npm downloads**, with commits, releases or reviews in the last 3 months; or
- Other routes, e.g. a repo with 20+ unique external contributors with merged PRs in the
  last 12 months.
- Acceptance is at Anthropic's discretion even when you meet a threshold.

## Where this account stands (2026-12-09)

`TTurath` has one public repo with no stars yet, so it does **not** qualify today.
There is no setting that makes an account "fit" — the program checks real stars,
downloads and contributors. Buying or faking stars breaks GitHub's terms and would get the
application rejected.

## The honest path

What this repo already has: an MIT license, a clear README in Arabic and English, a
contribution guide, CI, and a useful product (an agency template others can fork).

To grow toward eligibility:
1. Make the agency template genuinely reusable: a `Use this template` button
   (repo Settings → Template repository), and a 2-minute demo GIF in the README.
2. Share it where Claude Code users are: GitHub topics (`claude-code`, `ai-agents`,
   `subagents`), Arabic dev communities, a short write-up on dev.to / LinkedIn.
3. Label easy issues `good first issue` so outside contributors can help.
4. Release versions (`v0.1.0`, …) with changelogs so the project shows ongoing maintenance.

Until then, a paid Claude Pro or Max plan is what powers the agency; the GitHub automation
uses that same subscription through `claude setup-token`.
