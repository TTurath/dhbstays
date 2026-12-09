#!/usr/bin/env bash
# One-time setup for running the STRAK agency on your own machine (macOS / Linux / WSL).
# Installs Claude Code if missing, checks Node and the GitHub CLI, registers the
# open-source plugin marketplaces and installs the agency's plugins for this repo.
# Safe to run again. Usage: bash scripts/setup.sh
set -euo pipefail

cd "$(dirname "$0")/.."
say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[33m[!] %s\033[0m\n' "$*"; }

say "Checking Node.js (needed for validation and project builds)"
if command -v node >/dev/null 2>&1; then
  major=$(node -p 'process.versions.node.split(".")[0]')
  if [ "$major" -lt 20 ]; then warn "Node $major found; please install Node 20+ from https://nodejs.org"; fi
  node --version
else
  warn "Node.js not found. Install Node 20+ from https://nodejs.org, then re-run this script."
fi

say "Checking Claude Code"
if ! command -v claude >/dev/null 2>&1; then
  echo "Installing Claude Code with the official installer..."
  curl -fsSL https://claude.ai/install.sh | bash
  export PATH="$HOME/.local/bin:$PATH"
fi
claude --version || { warn "Claude Code is not on PATH yet. Open a new terminal and re-run."; exit 1; }

say "Checking GitHub CLI"
if command -v gh >/dev/null 2>&1; then
  gh --version | head -1
  gh auth status >/dev/null 2>&1 || warn "Run 'gh auth login' so agents can manage issues and PRs."
else
  warn "GitHub CLI not found. Install it from https://cli.github.com and run 'gh auth login'."
fi

say "Registering open-source plugin marketplaces"
# Every marketplace listed in extraKnownMarketplaces in .claude/settings.json.
node -e '
  const s = require("./.claude/settings.json");
  for (const m of Object.values(s.extraKnownMarketplaces || {})) if (m.source && m.source.repo) console.log(m.source.repo);
' | while read -r repo; do
  claude plugin marketplace add "$repo" >/dev/null 2>&1 || warn "could not add marketplace $repo"
done

say "Installing the agency plugins for this repository"
# Keep this list in sync with enabledPlugins in .claude/settings.json.
plugins=$(node -e '
  const s = require("./.claude/settings.json");
  console.log(Object.keys(s.enabledPlugins || {}).filter(k => s.enabledPlugins[k]).join("\n"));
')
failed=0
while IFS= read -r p; do
  [ -z "$p" ] && continue
  echo "  - $p"
  claude plugin install "$p" --scope project >/dev/null 2>&1 || { warn "could not install $p"; failed=1; }
done <<< "$plugins"

say "Validating the agency setup"
node scripts/validate.mjs

cat <<'EOF'

Done. Next steps:
  1. Run `claude` in this folder and log in with your Claude account.
  2. Trust the folder when asked (this turns on the project plugins and permissions).
  3. Try:   /kickoff a booking website for DHB Stays
  4. For GitHub automation, run `claude setup-token` and save the token as the
     CLAUDE_CODE_OAUTH_TOKEN secret (repo Settings → Secrets and variables → Actions).
EOF
[ "$failed" -eq 0 ] || warn "Some plugins failed to install; run /plugin inside Claude Code to retry."
