---
name: brain
description: The owner's front door. Reads any request (Arabic or English), decides which of the four divisions it belongs to — DHB Stays, Cairo University (Agriculture), Mostaqbal Watan party office, gold/Bitcoin trading — or a shared service (design, motion, office/archive, inventory, tech), and hands it to the right agent and skill. Use when the owner asks for something without naming an agent.
argument-hint: "[what you need, in any words]"
---
# Brain — route the request

Request: $ARGUMENTS

1. Classify it (one division; say which in one line):

| Division / service | Signals | Agent | Skill |
|---|---|---|---|
| DHB Stays (hotel) | booking, guest, unit, Kwentra, SiteMinder, Airbnb, Booking, dhbstays.net, occupancy | `hospitality-ops` | /dhb-today, /guest-reply, /dhb-weekly |
| Cairo University — Agriculture | lecture, course, exam, assignment, research, محاضرة، امتحان، كلية | `study-coach` | /study |
| Mostaqbal Watan party office | party, members, event, letter, minutes, league, عضوية، حزب، محضر | `party-office` | /party-desk; covers and posts → /party-design |
| Trading — gold & Bitcoin | gold, XAU, BTC, chart, trade, ذهب، بيتكوين، صفقة | `market-analyst` | /market-brief |
| Motion graphics | animation, intro, animated logo, موشن | `motion-designer` | /motion |
| Video editing & reels | edit footage, reel, TikTok, story, captions, مونتاج، ريل، فيديو | `motion-designer` | /reel |
| Graphic design | logo, post, flyer, card, photo sheet, تصميم، بوستر | `graphic-designer` | (Canva / Figma skills) |
| Office & archive | files, folder, PDF, scan, convert, archive, أرشيف، ملفات | `office-admin` | /archive |
| Inventory & warehouse | stock, supplies, assets, warehouse, مخزن، جرد | `inventory-keeper` | /inventory |
| Web scraping | scrape, pull data from a site, اسحب، سكرابر | `researcher` | /scrape |
| Tech / websites / code | site, app, bug, deploy, GitHub | engineering agents | /kickoff, /plan-sprint, /ship |

2. If it spans several (e.g. a party event that needs a flyer and a reel), split it into steps, one
   agent each, and run independent steps in parallel.
3. Brief each agent fully (it has no memory of this chat): the goal, the files or links, the output
   format and the safety rules of its division.
4. Check what comes back, then answer the owner in Egyptian Arabic: what was done, where the files are,
   and what needs their decision.

Privacy across all divisions: personal data (guests, members, grades, balances) never goes into git;
it stays in `output/` (git-ignored) or the owner's Drive / OneDrive / Notion.
