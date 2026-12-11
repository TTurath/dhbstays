# DHB desk tools

The scripts and templates that the owner's separate Claude chats built on the laptop
(`C:\Users\LOQ\Desktop\DHB STAYS`), collected here so they are versioned in one place.

**Code only.** Folder names mirror the laptop folder, so a file can be copied back and run as
before. Rates, reports, quotes, guest scans, vouchers, licences and photos stay on the laptop
(or the owner's Drive / OneDrive); `.gitignore` and `scripts/dhb-desk.test.mjs` keep them out.

| Folder | What it does | Run from |
|---|---|---|
| `Channels/Trip.com/_tools/build_trip_6m.py` | Trip.com 6-month pricing model (xlsx) and upload CSVs | the `DHB STAYS` folder |
| `Weekly Calendar/` | Weekly unit calendar (HTML/PDF) and upcoming-bookings review (Kwentra + SiteMinder cross-check). Copy `config.example.json` to `config.json` | `Weekly Calendar/` |
| `Occupancy Calendar/` | Older occupancy-by-room-type page (5 Nov 2026), likely replaced by the weekly calendar | `Occupancy Calendar/` |
| `Reports/_tools/daily_sales.py` | Daily sales sheet + voucher covers from Kwentra "Actual Arrival" export | `Reports/_tools/` |
| `Quotation/`, `Group Quotes/`, `Partnerships/OTi/` | Quote, group quote, travel-trade net rates and partner proposal generators (JSON + Jinja HTML → PDF). Client JSON files stay local | each folder |
| `Website/` | dhbstays.net page templates and build scripts (home, downtown, about, contact, properties, unit types, services) and WPCode PHP snippets (Kwentra webhook, leads, availability, SEO, properties) | each page folder |
| `DHB Units Database/ZKBio Clean Setup Plan.md` | Plan for the ZKTeco / ZKBio lock and room-type setup | — |

Python needs `openpyxl`, `xlrd`, `pymupdf`, `jinja2`, `segno`, `pillow` (most are in `tools/requirements.txt`).
PDF output uses a headless Chrome/Edge on the laptop.

The PHP files are pasted into WPCode on dhbstays.net. Changing the live site still needs the owner's OK.
