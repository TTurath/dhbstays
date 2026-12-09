# Datadog (site US5) — in the app and in Claude

Your Datadog account is on **US5**: `https://us5.datadoghq.com`. Datadog Pro comes free with
the GitHub Student Developer Pack. It's wired in at two levels:

1. **The app sends data to Datadog**: request traces, errors, logs, Node runtime metrics and
   DHB business metrics (bookings by channel, check-ins, check-outs, rejected bookings).
2. **Claude reads Datadog**, so you can ask "why was the app slow last night?" or "how many
   Airbnb bookings this week?" and Claude queries your dashboards, logs, traces and monitors.

Never paste Datadog keys into chat or commit them. They go only into Heroku config vars,
or your local `.env`.

## A. Connect Datadog to Claude (do this once)

**Claude app / claude.ai:** Settings → Connectors → find **Datadog** → Connect, then sign in
with your Datadog account (OAuth). Pick the US5 site when asked.

**Claude Code (terminal):** the `datadog` plugin is enabled in this repo's `.claude/settings.json`.
In Claude Code:

1. Run `/ddsetup` and choose site **us5**. This points the plugin at `mcp.us5.datadoghq.com`.
2. Run `/reload-plugins`, then `/mcp` → select `plugin:datadog:mcp` → authenticate (OAuth in the browser).
3. Optional: `/ddtoolsets` to switch on more tool groups (APM, logs, monitors, dashboards, incidents…).

## B. Send app data to Datadog (Heroku)

1. In Datadog: Organization Settings → **API Keys** → New key, name it `heroku-dhb-stays`.
2. Add the Datadog Agent buildpack and settings:

```bash
heroku labs:enable runtime-dyno-metadata -a dhb-stays-app
heroku buildpacks:add --index 1 https://github.com/DataDog/heroku-buildpack-datadog.git -a dhb-stays-app
heroku config:set -a dhb-stays-app \
  DD_SITE=us5.datadoghq.com DD_ENV=production DD_SERVICE=dhb-stays-web \
  DD_LOGS_INJECTION=true DD_RUNTIME_METRICS_ENABLED=true DD_DYNO_HOST=false \
  NODE_OPTIONS="--import dd-trace/initialize.mjs"
heroku config:set -a dhb-stays-app DD_API_KEY=<paste the key here in YOUR terminal>
```

3. Logs: add a log drain (replace the key in your terminal, not in chat):

```bash
heroku drains:add "https://http-intake.logs.us5.datadoghq.com/api/v2/logs?dd-api-key=<KEY>&ddsource=heroku&service=dhb-stays-web&env=production" -a dhb-stays-app
```

4. Redeploy. The startup log line says `datadog on`. Traces appear in APM → Services → `dhb-stays-web`.

Without `NODE_OPTIONS` the app runs normally and sends nothing (that's how tests and local dev run).

## C. Dashboard and monitors

- `ops/datadog/dashboard.json`: Dashboards → New Dashboard → ⚙ → Import dashboard JSON.
  Shows traffic, latency, errors, Node health, bookings by channel, rejected bookings, check-ins/outs and error logs.
- `ops/datadog/monitors.json`: two monitors (error rate > 5%, slow pages p95 > 1.5 s). Create each
  under Monitors → New Monitor → Import from JSON, or ask Claude to create them through the Datadog plugin.
  Notifications go to `@email` by default: change the `message` to your address or a Slack channel.

## Business metrics the app sends

| Metric | Tags | When |
|---|---|---|
| `dhb.reservation.created` | `channel`, `status` | New booking saved |
| `dhb.reservation.updated` | `channel`, `status` | Booking edited |
| `dhb.reservation.rejected` | `reason` (`err.overlap`, `err.capacity`…) | Form refused |
| `dhb.reservation.checked_in` / `checked_out` / `cancelled` / `confirmed` | | Status button |

Tags never contain guest names or phone numbers.

## Other Student Pack monitoring

Sentry (also in the Pack) overlaps with Datadog error tracking. Datadog alone is enough for now.
