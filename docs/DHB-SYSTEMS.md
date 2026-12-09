# DHB Stays — one place for everything

ملخص: مش محتاج برنامج جديد. Claude هو الواجهة الواحدة: بيقرأ إشعارات الحجز من SiteMinder وKwentra في
Gmail، والتقويم، والموقع، ويعمل لك ملخص اليوم والتقرير الأسبوعي ومسودات الرد على الضيوف. أنت بتوافق
قبل أي إرسال أو تعديل.

```
                    Airbnb · Booking.com · Expedia · …
                                   │  rates / availability ⇅ bookings
                             ┌─────┴──────┐
   dhbstays.net  ─ bookings ─►│ SiteMinder │  channel manager
   (WordPress)               └─────┬──────┘
                                   │  2-way connection (ask Kwentra/SiteMinder — see checklist)
                             ┌─────┴──────┐
                             │  Kwentra   │  PMS: reservations, front office, housekeeping, billing
                             └─────┬──────┘
                                   │  booking / change / cancel emails
                             ┌─────┴──────┐
                             │   Gmail    │◄── guest messages
                             └─────┬──────┘
                                   │  Claude connectors (read; drafts only)
                       ┌───────────┴───────────┐
                       │ Claude + STRAK agency │  /dhb-today · /dhb-weekly · /guest-reply
                       └───────────────────────┘
```

## What Claude does with each system

| System | Today | How |
|---|---|---|
| Gmail | Reads booking notifications and guest messages; creates reply **drafts** | Gmail connector (already connected) |
| Google Calendar | Reads cleaning/maintenance/viewing events | Calendar connector (already connected) |
| Google Sheets | Optional weekly totals sheet (asks first) | Sheets connector (already connected) |
| SiteMinder | Reads its emails and any export you share | No official Claude connector. Third-party "SiteMinder MCP" servers exist but need SiteMinder partner API access and are not vetted — **not enabled** |
| Kwentra | Reads its emails and any export you share | No public API or connector found. Ask Kwentra (checklist) |
| dhbstays.net | Reads public pages; can audit content and SEO | Optional: the **Hostinger** connector (site/DNS) or **WordPress** connector — connect in claude.ai → Settings → Connectors if you want Claude to edit the site (it will still ask before changes) |
| Datadog (US5) | Monitoring for anything we deploy | Datadog connector / plugin (see products/dhb-stays-web/docs/DATADOG.md) |

## Daily use (in Claude, Arabic or English)

| Say | What happens |
|---|---|
| `/dhb-today` or "إيه اللي عندنا النهاردة؟" | Arrivals, departures, new/changed/cancelled bookings, mismatches between SiteMinder and Kwentra, unanswered guests |
| `/guest-reply` + paste the message | A reply in the guest's language, saved as a Gmail draft for you to send |
| `/dhb-weekly` | Bookings, revenue, cancellations by channel; next-30-day occupancy and gaps; top 3 actions |

Fill in `projects/dhb-stays/knowledge.md` (check-in time, policies, units). The agents refuse to guess
anything that is not there.

## Owner checklist (questions to ask the vendors)

**Kwentra support**
1. Is our Kwentra connected to SiteMinder two-way (rates/availability out, reservations in)? If not, can it be?
2. Can Kwentra email a daily arrivals/departures report and every new/modified/cancelled reservation to our Gmail?
3. Is there an API or scheduled export (CSV/Excel to email or Google Drive)? That lets Claude read complete data.

**SiteMinder support**
1. Is dhbstays.net connected (SiteMinder booking engine / website channel), or only the OTAs?
2. Turn on email notifications for new / modified / cancelled bookings to our Gmail.
3. Can reservation and revenue reports be scheduled to email weekly?

**Gmail**
- Create a Gmail filter + label `DHB/Bookings` for emails from SiteMinder and Kwentra. The skills search
  by sender and subject, so the label is a convenience, not a requirement.

## Why no new app
The owner decided (2026-12-09) that Kwentra + SiteMinder + dhbstays.net + Claude cover operations. The
staff web app in `products/dhb-stays-web/` was merged earlier but is **not deployed**; keep it as an option
(e.g. if Kwentra is replaced) or remove it later with the owner's OK.
