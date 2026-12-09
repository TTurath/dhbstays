# DHB Stays — Status

> Owner agent: project-manager · Last updated: 2026-12-09

## Done
- Pivot: Claude ties Kwentra + SiteMinder + dhbstays.net + Gmail together (no new app). Agent
  `hospitality-ops`, skills `/dhb-today`, `/guest-reply`, `/dhb-weekly`, knowledge base to fill in.
- ruflo added (swarms + animated `/ruflo` console); animated agency HQ page `hq/index.html`.
- Tasks #4–#9 opened for the agents.
- Web app sprint 1 (`products/dhb-stays-web/`): login/roles, units, reservations with
  no-double-booking guard, today board, housekeeping, users, audit, Arabic/English.
- 29 automated tests (real MongoDB replica set), CI workflow `web-app.yml`.
- Datadog: tracing + logs + business metrics in the app; dashboard and monitors in `ops/datadog/`;
  `datadog` Claude plugin enabled for the repo.
- Deploy guide for Atlas + Heroku + `app.dhbstays.net`.

## In progress
| Issue | Owner agent | Left to do |
|---|---|---|
| Web app PR | code-reviewer | Owner review and merge |

## Blocked (waiting on the owner)
| Item | Blocked by | Who can unblock |
|---|---|---|
| Go live (web app — optional, on hold) | Owner decided no new app | Owner |
| Hotel facts for guest replies | `projects/dhb-stays/knowledge.md` TODOs | Owner |
| Bots on GitHub | `CLAUDE_CODE_OAUTH_TOKEN` secret, Pages switched on (#9) | Owner |
| Datadog data | API key in Heroku config | Owner (DATADOG.md) |
| Claude ↔ Datadog | OAuth sign-in | Owner (Settings → Connectors → Datadog) |

## Next
1. Owner follows `products/dhb-stays-web/docs/DEPLOY.md`.
2. Sprint 2: iCal sync with Airbnb, Booking.com and dhbstays.net.
