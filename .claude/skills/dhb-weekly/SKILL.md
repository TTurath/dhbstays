---
name: dhb-weekly
description: DHB Stays weekly business report — bookings, nights, revenue and cancellations by channel and unit from SiteMinder and Kwentra emails, occupancy for the next 30 days, and the top three actions. Use on Sundays or when asked how the business is doing.
argument-hint: "[week start date, default last 7 days]"
---
# DHB Stays — weekly report

Period: $ARGUMENTS (if empty: the last 7 days, Africa/Cairo)

1. Gather booking, modification and cancellation emails from SiteMinder and Kwentra in Gmail for the period
   and for stays in the next 30 days (same search as `/dhb-today`, wider window). Use exports the owner
   shared under `output/` if present (a Kwentra or SiteMinder CSV is more complete than emails).
2. Compute, and show your numbers' sources:
   - New bookings, room-nights and value per channel (keep currencies separate unless a rate is given)
   - Cancellations and cancellation rate per channel
   - Average stay length and booking lead time
   - Next 30 days: booked nights per unit ÷ available nights = occupancy; gaps of 2+ free nights per unit
3. Arabic summary first (5 lines), then tables, then the **top three actions** (e.g. "Pyramids unit has 9
   free nights next week — lower the rate in SiteMinder or post an offer on the site").
4. Save to `output/weekly/<week>.md`. If the owner asks, also append the totals (no guest names) to a
   Google Sheet they name — ask first.
