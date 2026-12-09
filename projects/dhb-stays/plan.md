# DHB Stays — Plan

> Owner agent: software-architect · Status: sprint 1 built, awaiting deploy · Last updated: 2026-12-09

## Architecture

```
guests ──► dhbstays.net (WordPress, Hostinger)          unchanged
staff  ──► app.dhbstays.net ─ Cloudflare ─ Heroku (Node 22, Express 5, EJS)
                                              │
                                              ├── MongoDB Atlas (replica set, transactions)
                                              └── Datadog US5 (APM, logs, metrics) ◄── Claude (Datadog plugin/connector)
```

- Server-rendered pages, no front-end build; RTL Arabic by default.
- All money in whole EGP; all dates are `YYYY-MM-DD` in Africa/Cairo.
- Student Pack covers hosting: Heroku credit, Atlas free tier (+$50 credit), Datadog Pro.

## Data model (MongoDB)
| Collection | Key fields |
|---|---|
| users | username (unique), role, passwordHash (scrypt), tokenVersion, active |
| units | code (unique), location, type, capacity, basePrice, status, active, bookingRev |
| reservations | unitId, unitCode, guestName, phone (+E.164), checkIn, checkOut, nights, status, channel, channelRef (unique per channel), total, paid |
| audit | at, user, action, entity, entityId, details |

**ADR-001 — double-booking guard.** Every save runs in a transaction that first increments the
unit's `bookingRev`. Two concurrent bookings on one unit write the same document, so MongoDB
aborts one; the driver retries it and it then sees the other booking and fails the overlap check.
Proven by a test that fires 8 parallel bookings (exactly 1 succeeds).

## Integrations and credentials needed (owner sets them; never in git or chat)
| What | Where it goes |
|---|---|
| Atlas connection string | Heroku config `MONGODB_URI` |
| Session secret | Heroku config `SESSION_SECRET` (generated) |
| Datadog API key | Heroku config `DD_API_KEY` + log drain URL |
| Datadog for Claude | OAuth sign-in (connector / `/mcp`) — no key needed |
| Cloudflare | CNAME `app` → Heroku DNS target |

## Milestones
| # | Milestone | Done when | Target |
|---|---|---|---|
| 1 | Sprint 1 app | 29 tests pass in CI, PR reviewed | 2026-12 |
| 2 | Live at app.dhbstays.net | `/health` OK over HTTPS, admin can log in, Datadog shows traces | after owner does DEPLOY.md |
| 3 | Channel sync (iCal) | Airbnb/Booking/WP Rentals blocks show in the app and vice versa | sprint 2 |
| 4 | Payments + reports | Monthly occupancy/ADR/RevPAR export | sprint 3 |

## Risks
- Guest personal data: kept minimal (no IDs); database access limited to the app user.
- Single Heroku dyno: restarts briefly on deploy; fine for staff use.
- iCal sync is pull-based (delays of 15–60 min on channels' side): still a manual check for same-day bookings.
