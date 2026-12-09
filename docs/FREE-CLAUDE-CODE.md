# Free Claude Code (opt-in): Claude Code on NVIDIA's free models

[Free Claude Code](https://github.com/Alishahryar1/free-claude-code) (FCC) is an open-source local proxy
(AGPL-3.0, ~72k stars, not a fork) that lets the Claude Code app talk to other model providers. With
an NVIDIA NIM key it runs Claude Code on NVIDIA's free models (default: Nemotron 3 Ultra).

**It is not Claude.** The answers come from NVIDIA's model, so expect weaker results on hard work.
Use it to save Claude usage on throwaway or public tasks; keep the agency's real work on Claude.

## Privacy rule (read first)

NVIDIA's free trial **records what you send**. Through FCC, never send:

- guest names, phones, IDs, bookings or chat exports (DHB Stays)
- grades, party member lists, balances or trading journals
- `products/dhb-stays-web/`, `.env` files, keys or anything not already public

OK to use it for: public docs, practice code, learning, drafts with no personal data.
When in doubt, use normal Claude Code (`claude`), not `fcc-claude`.

## Install (on your own machine, once)

```bash
scripts/setup-free-claude-code.sh
```

The script does not run `curl | sh` blind. It downloads FCC's official installer to a temp file,
shows its SHA-256, runs it with `--dry-run` so you see every command, and only installs after you type
`yes`. It needs a real terminal, because the installer asks which coding agents to add:
**answer yes only to Claude Code.** If run without a terminal, the installer would add all eleven agents
(Codex, Grok, Aider, …), each through its own `curl | sh`, so the script refuses.

What the installer does (checked 2026-12-09): installs `uv`, then `uv tool install free-claude-code`
(Python 3.14, in your user folder, no `sudo`), adds the uv tool folder to `PATH`, and on macOS a
menu-bar launcher. Logs go to `~/.fcc/logs/`.

Windows: use the PowerShell line in FCC's README instead of the script.

## Set the NVIDIA key (in the browser, never in a file here)

1. Make a free key at [build.nvidia.com/settings/api-keys](https://build.nvidia.com/settings/api-keys).
2. Start FCC: `fcc-server` (or the menu-bar/tray icon). It opens the Admin UI (local, `127.0.0.1:8082`).
3. **Providers → NVIDIA NIM → Add key → Save.** Leave `MODEL` on the default Nemotron 3 Ultra.

The key stays in FCC's own settings on your machine. Never put it in this repo, `.env` or a commit.

## Use

```bash
fcc-claude      # Claude Code, routed through FCC to NVIDIA
claude          # normal Claude Code on your Claude plan (use this for agency and hotel work)
```

## Remove

```bash
uv tool uninstall free-claude-code
rm -rf ~/.fcc
```
