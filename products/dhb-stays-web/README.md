# DHB Stays — staff web app

نظام إدارة داخلي لفريق DHB Stays: الحجوزات، الوحدات، التنظيف، ولوحة "اليوم". بالعربي (افتراضي) والإنجليزي.
Internal app for the DHB Stays team. The public site **dhbstays.net** (WordPress) stays as it is; this app
runs next to it at **app.dhbstays.net**.

| Screen | Who | What |
|---|---|---|
| Today `/` | everyone | Arrivals, departures, in-house, units to clean, occupancy |
| Reservations `/reservations` | admin, front office, viewer | Search/filter, create, edit, check in/out, cancel |
| Units `/units` | everyone (admin edits) | Unit list, prices, capacity, status |
| Housekeeping `/housekeeping` | admin, front office, housekeeping | Mark units ready / needs cleaning / maintenance |
| Users `/users` | admin | Staff accounts and roles |

**Guarantees** (each has a test):
- A unit can never be double-booked. Bookings run in a MongoDB transaction that locks the
  unit; 8 parallel bookings of the same nights → exactly 1 succeeds. Back-to-back stays are fine.
- Status rules: inquiry → confirmed → checked in → checked out; check-out marks the unit dirty.
- Same Airbnb/Booking reference can't be entered twice.
- Every change is written to an `audit` collection (who, what, when).
- Passwords: scrypt. Sessions: signed cookie, ended on password reset or deactivation.
  Login throttling, CSRF origin check, strict CSP, all output HTML-escaped.

## Run locally

```bash
npm install
cp .env.example .env          # then set SESSION_SECRET and MONGODB_URI
npm run create-admin          # with ADMIN_USERNAME and ADMIN_PASSWORD set in the environment
npm run dev                   # http://localhost:3000
npm test                      # 29 tests against a real in-memory MongoDB replica set
```

Stack: Node 22, Express 5, EJS, MongoDB 7 driver, helmet. No front-end build step.

- Deploy (MongoDB Atlas + Heroku + Cloudflare `app.dhbstays.net`): [docs/DEPLOY.md](docs/DEPLOY.md)
- Monitoring with Datadog (US5) and Claude: [docs/DATADOG.md](docs/DATADOG.md)

## Code map

| Path | |
|---|---|
| `src/domain/` | Business rules: reservations (overlap, transitions), units, dates (Africa/Cairo), text/phone cleanup |
| `src/routes/` | One router per screen |
| `src/auth.js` | Passwords, sessions, roles, CSRF guard, login throttle |
| `src/i18n.js` | Arabic + English strings (a test checks both have the same keys) |
| `src/metrics.js` | Business metrics to Datadog (no-op when Datadog is off) |
| `views/`, `public/` | EJS pages and one stylesheet (RTL-aware) |
| `test/` | Domain, booking-race and HTTP tests |

## Not built yet (next sprint)

iCal sync with Airbnb/Booking.com and the dhbstays.net WP Rentals calendar, payments ledger,
rate calendar, reports export. See `projects/dhb-stays/plan.md`.
