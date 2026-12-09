#!/usr/bin/env bash
# Sends Claude Code usage (tokens, cost, sessions, tools) from THIS machine to Datadog Agent Console.
# Usage: scripts/setup-datadog-telemetry.sh            (asks for the Datadog API key, hidden)
#        DD_SITE=us5.datadoghq.com scripts/setup-datadog-telemetry.sh
# Writes only to ~/.claude/settings.json (your user settings, never this repo). Restart Claude Code after.
set -euo pipefail
SITE="${DD_SITE:-us5.datadoghq.com}"
SETTINGS="$HOME/.claude/settings.json"

if [[ -z "${DD_API_KEY:-}" ]]; then
  read -r -s -p "Datadog API key (Organization Settings → API Keys): " DD_API_KEY; echo
fi
[[ -n "$DD_API_KEY" ]] || { echo "No key given." >&2; exit 1; }

mkdir -p "$(dirname "$SETTINGS")"
[[ -f "$SETTINGS" ]] || echo '{}' > "$SETTINGS"
cp "$SETTINGS" "$SETTINGS.bak"

DD_API_KEY="$DD_API_KEY" SITE="$SITE" SETTINGS="$SETTINGS" node -e '
const fs = require("fs");
const { SETTINGS, SITE, DD_API_KEY } = process.env;
const s = JSON.parse(fs.readFileSync(SETTINGS, "utf8") || "{}");
s.env = Object.assign(s.env || {}, {
  CLAUDE_CODE_ENABLE_TELEMETRY: "1",
  OTEL_METRICS_EXPORTER: "otlp",
  OTEL_LOGS_EXPORTER: "otlp",
  OTEL_EXPORTER_OTLP_METRICS_PROTOCOL: "http/protobuf",
  OTEL_EXPORTER_OTLP_LOGS_PROTOCOL: "http/protobuf",
  OTEL_EXPORTER_OTLP_METRICS_ENDPOINT: `https://otlp.${SITE}/v1/metrics`,
  OTEL_EXPORTER_OTLP_LOGS_ENDPOINT: `https://otlp.${SITE}/v1/logs`,
  OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE: "delta",
  OTEL_EXPORTER_OTLP_HEADERS: `dd-api-key=${DD_API_KEY}`,
  OTEL_RESOURCE_ATTRIBUTES: "service.name=claude-code,deployment.environment.name=strak-agency",
});
fs.writeFileSync(SETTINGS, JSON.stringify(s, null, 2) + "\n");
'
chmod 600 "$SETTINGS"
echo "Done. Restart Claude Code; usage appears in Datadog → Agent Console within a few minutes."
echo "Backup of your old settings: $SETTINGS.bak"
