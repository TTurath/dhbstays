#!/usr/bin/env bash
# Opt-in: installs Free Claude Code (github.com/Alishahryar1/free-claude-code) on THIS machine so that
# `fcc-claude` runs Claude Code on NVIDIA's free models. Read docs/FREE-CLAUDE-CODE.md first:
# NVIDIA's free tier records prompts, so no guest data or private code goes through it.
# Usage: scripts/setup-free-claude-code.sh   (macOS / Linux / WSL, in a real terminal)
# Writes nothing to this repo and never asks for or stores an API key.
set -euo pipefail
URL="https://raw.githubusercontent.com/Alishahryar1/free-claude-code/main/scripts/install.sh"

if ! [[ -t 0 && -t 1 ]]; then
  echo "Run this in a terminal: the installer asks which agents to install (choose only Claude Code)." >&2
  echo "Without a terminal it would install all eleven agents, so this script stops here." >&2
  exit 1
fi
command -v curl >/dev/null || { echo "curl is required." >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsSL "$URL" -o "$tmp/install.sh"
sh -n "$tmp/install.sh" || { echo "Downloaded installer is not valid shell. Stopping." >&2; exit 1; }

if command -v sha256sum >/dev/null; then sum="$(sha256sum "$tmp/install.sh")"; else sum="$(shasum -a 256 "$tmp/install.sh")"; fi
echo "Installer: $URL"
echo "SHA-256:   ${sum%% *}"
echo "Saved at:  $tmp/install.sh  (open it now in another window if you want to read it)"
echo
echo "== Dry run: commands the installer would run =="
sh "$tmp/install.sh" --dry-run </dev/null | cat || true
echo "(The dry run lists every agent; the real install lets you pick only Claude Code.)"
echo
echo "When it asks which coding agents to install, answer YES only to Claude Code."
read -r -p "Install Free Claude Code now? Type yes: " answer
[[ "$answer" == "yes" ]] || { echo "Cancelled. Nothing installed."; exit 0; }

sh "$tmp/install.sh"

cat <<'NEXT'

Next:
  1. Free key: https://build.nvidia.com/settings/api-keys
  2. Run `fcc-server`, open the Admin UI → Providers → NVIDIA NIM → Add key → Save.
  3. Start Claude Code through it: `fcc-claude`. For hotel and agency work keep using `claude`.
NEXT
