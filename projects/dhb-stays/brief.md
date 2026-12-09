# DHB Stays — Brief

> Owner agent: product-strategist · Status: draft (needs owner review) · Last updated: 2026-12-09

## ملخص
نظام لإدارة وحدات الإقامة القصيرة (DHB Stays): الحجوزات، الضيوف، الوحدات، الأسعار، التنظيف
والصيانة — مبني حالياً على Google Sheets + Apps Script.

## What exists
`products/dhb-stays-pms/` — core helpers and a V2 setup routine that builds 16 sheets:
README, Settings, Users, Units, Reservations, Guests, Prices, MaintenanceLog, Listings,
CountryCodes, CleaningRequests, UnitDailyChecklist, UnitStatusHistory, Imports_Raw,
Import_Errors, AuditLog. Roles: Admin, FrontOffice, Housekeeping, Security, Viewer.
The import aliases show reservations come in as CSV exports (confirmation code, guest,
check-in/out, nights…), most likely from Airbnb-style channels.

## Users
- Front office — check guests in/out, see today's arrivals and departures.
- Housekeeping — cleaning requests and the daily unit checklist.
- Owner/admin — occupancy, revenue, prices, maintenance.

## MVP candidates (to confirm with the owner)
- [ ] Run `DHB_SETUP_V2()` on a real copy of the spreadsheet and fix what breaks.
- [ ] Import reservations from the channel CSV into `Reservations` and `Guests`, with errors
      going to `Import_Errors`.
- [ ] Today view: arrivals, departures, units to clean.
- [ ] Monthly report: occupancy, ADR, RevPAR per unit.

## Open questions for the owner
1. Which booking channels do you use, and can you share a sample export with personal data removed?
2. How many units, and how many staff use the sheet?
3. Should this stay in Google Sheets, or move to a web app with a database later?
