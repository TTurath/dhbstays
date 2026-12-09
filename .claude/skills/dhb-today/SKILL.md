---
name: dhb-today
description: DHB Stays daily brief — today's and tomorrow's arrivals, departures, new bookings, changes and cancellations from SiteMinder and Kwentra emails, plus anything that needs the owner. Use every morning or when asked "what's happening today".
argument-hint: "[date, default today]"
---
# DHB Stays — daily brief

Date: $ARGUMENTS (if empty: today in Africa/Cairo)

Hand this to the `hospitality-ops` agent, or do it directly with these steps.

1. **Collect (read-only, in parallel):**
   - Gmail, last 3 days: `(from:siteminder OR from:kwentra OR subject:(reservation OR booking OR cancellation OR modification OR حجز OR إلغاء)) newer_than:3d`.
     Read each message, extract: channel, booking ref, unit/room, guest name, check-in, check-out, guests, total + currency, status (new / modified / cancelled).
   - Gmail, unanswered guest messages from the last 2 days (Airbnb/Booking.com message notifications, direct emails).
   - Google Calendar: today's and tomorrow's events (cleaning, maintenance, viewings).
   - `projects/dhb-stays/knowledge.md` for units and policies.
2. **Check consistency:** a booking that was modified or cancelled in SiteMinder must show the same in Kwentra's emails;
   two bookings on the same unit and nights = overbooking. Put every mismatch first.
3. **Write the brief** (Arabic first, then a short English version):
   - ⚠️ Needs action now (mismatches, overbookings, unanswered guests > 12 h)
   - Arrivals today / tomorrow — unit, guest first name, nights, channel, balance if known
   - Departures today — unit → needs cleaning
   - New bookings, changes, cancellations since yesterday — count by channel and total value
   - What I could not check (e.g. a system not connected)
4. Save the full version with guest names to `output/daily/<date>.md` (git-ignored). In chat, use first names only.

Never send anything. Offer to draft replies with `/guest-reply`.
