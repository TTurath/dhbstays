# DHB Stays — Status

> Owner agent: project-manager · Last updated: 2026-12-09

## Done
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
| Go live | Atlas cluster, Heroku app, Cloudflare CNAME | Owner (DEPLOY.md) |
| Datadog data | API key in Heroku config | Owner (DATADOG.md) |
| Claude ↔ Datadog | OAuth sign-in | Owner (Settings → Connectors → Datadog) |

## Next
1. Owner follows `products/dhb-stays-web/docs/DEPLOY.md`.
2. Sprint 2: iCal sync with Airbnb, Booking.com and dhbstays.net.
