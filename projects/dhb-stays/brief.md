# DHB Stays — Brief

> Owner agent: product-strategist · Status: approved direction (Claude + existing systems) · Last updated: 2026-12-09

## ملخص
نظام داخلي لفريق DHB Stays لإدارة الشقق الفندقية في القاهرة (وسط البلد، النيل، الأهرامات، المعادي):
الحجوزات، الوحدات، التنظيف، ولوحة اليوم. تطبيق ويب على **app.dhbstays.net** بجانب الموقع العام
**dhbstays.net** (WordPress) بدون ما نلمسه.

## Decision update (owner, 2026-12-09, later the same day)
No new app. The business already runs on **Kwentra** (PMS), **SiteMinder** (channel manager) and
**dhbstays.net**; Claude ties them together through Gmail, Calendar and Sheets (`docs/DHB-SYSTEMS.md`,
agent `hospitality-ops`, skills `/dhb-today`, `/guest-reply`, `/dhb-weekly`). The staff web app below is
merged but not deployed — kept as an option.

## Earlier decision (owner, 2026-12-09)
Move from Google Sheets to a web app now. The public site dhbstays.net (WordPress + WP Rentals on
Hostinger, DNS on Cloudflare) stays the guest-facing site; the new app is for staff.

## Users
- Front office — today's arrivals/departures, new bookings from WhatsApp/walk-in, check in/out.
- Housekeeping — which units need cleaning; mark them ready.
- Owner/admin — occupancy, all bookings, units, prices, staff accounts.

## MVP (sprint 1 — built in `products/dhb-stays-web/`)
- [x] Login with roles (admin, front office, housekeeping, viewer), Arabic + English
- [x] Units: code, location, type, capacity, base price, status
- [x] Reservations with a hard no-double-booking guarantee, status flow, channel + booking ref
- [x] Today board and housekeeping board
- [x] Audit log of every change
- [x] Datadog monitoring (traces, logs, business metrics) + Claude connected to Datadog

## Sprint 2 candidates
- iCal import/export: Airbnb, Booking.com and the WP Rentals calendar on dhbstays.net
- Payments ledger (deposits, balance, method), and receipts
- Rate calendar (seasonal prices), monthly report: occupancy, ADR, RevPAR per unit
- Import existing reservations from the Google Sheet / channel CSV

## Open questions for the owner
1. Which channels do you use today (Airbnb, Booking.com, WhatsApp, the website)?
2. How many units and staff? Who should get admin?
3. Do you want guests' national ID / passport numbers stored? (Adds legal duties; not stored now.)
