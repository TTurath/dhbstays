# Contributing

Thanks for helping! Good first contributions:

- **A new agent** — add `.claude/agents/<name>.md` (frontmatter: `name`, `description`,
  `tools`, `model`), list it in a department in `agency.json`.
- **A new workflow** — add `.claude/skills/<name>/SKILL.md` and list it in `agency.json`.
- **Better prompts** — sharper instructions, fewer words.
- **Translations** — Arabic and other languages for the README and templates.

Before opening a pull request:

```bash
node scripts/validate.mjs
```

Rules: no secrets or personal data in commits, one concern per PR, and describe how you tested.
By contributing you agree your work is released under the MIT license.
