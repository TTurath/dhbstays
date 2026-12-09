# AI stack: Claude, GitHub Copilot, GitHub Models, Datadog

The agency runs on Claude Code. GitHub's own AI takes the cheap, repetitive work so Claude's usage
goes to the work that needs it, and Datadog shows what every tool costs.

| Tool | What it does here | Cost | Status |
|---|---|---|---|
| Claude Code (this agency) | Planning, writing, agents, connectors, reviews that matter | Your Claude plan | Running |
| GitHub Models | First-pass triage of every new issue (`ai-triage.yml`): division label, owner agent, size | Free (rate-limited) | Added in this PR |
| GitHub Copilot code review | Automatic review comment on every PR, following `.github/copilot-instructions.md` | Copilot Pro (free with Student Pack) | Turn on once — below |
| GitHub Copilot coding agent | Assign an issue to Copilot → it opens a PR | Copilot Pro premium requests | Turn on once — below |
| Datadog Agent Console | Tokens, cost, sessions and tools for Claude Code and Copilot | Agent Console is in Preview; logs/metrics ingest may bill | `scripts/setup-datadog-telemetry.sh` |
| Datadog Synthetics | Uptime of dhbstays.net and the booking page every 5 min | ~$5 per 10k API test runs (list price) | Needs Synthetics enabled in the account |
| Free Claude Code (opt-in) | `fcc-claude`: Claude Code on NVIDIA's free models for public, throwaway work. **Not Claude; NVIDIA records prompts, so no guest data or private code** | Free (NVIDIA trial key) | `scripts/setup-free-claude-code.sh`, see `docs/FREE-CLAUDE-CODE.md` |
| FreeLLMAPI (local) | Free LLM tiers behind one OpenAI-style endpoint for experiments. **No guest or personal data** | Free (your own provider free tiers) | `scripts/setup-freellmapi.sh`, see `docs/FREELLMAPI.md` |

## Turn on Copilot (once, in the browser)

1. Claim **Copilot Pro** from the GitHub Student Developer Pack: github.com/settings/copilot.
2. Automatic PR reviews: repository **Settings → Rules → Rulesets → New branch ruleset** → target
   `main` → enable **Automatically request Copilot code review** → Save.
3. Coding agent: github.com/settings/copilot/coding_agent → enable for `TTurath/dhbstays`. Then on any
   issue choose **Assignees → Copilot**. Copilot reads `.github/copilot-instructions.md` and opens a PR;
   it never merges.
4. Copilot Chat in VS Code / JetBrains / github.com for quick questions — no Claude usage.

## Who does what (to make Claude's usage last)

| Work | Send it to |
|---|---|
| Sorting new issues, labels | GitHub Models (automatic) |
| First review of a PR | Copilot code review (automatic) |
| Small, well-specified code fixes from an issue | Copilot coding agent |
| Research, status, simple drafts | Claude Haiku/Sonnet agents (`researcher`, `client-success`) |
| Throwaway experiments, generic text with no personal data | FreeLLMAPI on your machine (`docs/FREELLMAPI.md`) |
| Hotel ops, the four divisions, connectors, design, architecture, security | Claude agents |

More ways to stretch Claude's usage:
- Turn off plugins a project doesn't use (`.claude/settings.local.json` → `false`); each one adds context.
- Start a fresh session per task and keep `CLAUDE.md` short; long sessions re-read everything.
- Type `/caveman` for long technical sessions: shorter replies, same facts (off by default; "stop caveman" ends it).
- Use `/fast` only when speed matters, and pick Sonnet/Haiku agents for routine work.
- Watch it: Datadog Agent Console shows tokens and cost per day, model and repo once telemetry is on.

Your Claude plan sets the usage limit itself; it can only be raised by changing the plan on claude.ai.

## Datadog: Claude Code usage

Run on each machine where you use Claude Code:

```bash
scripts/setup-datadog-telemetry.sh
```

It asks for a Datadog API key (hidden), writes OpenTelemetry settings to `~/.claude/settings.json`
(site US5, delta metrics, `service:claude-code`) and keeps a backup. Make sure a Logs index covers
`service:claude-code`. Data shows in **Datadog → Agent Console** within minutes. For Copilot, add the
**GitHub Copilot** integration tile in Datadog (daily spend and usage).
