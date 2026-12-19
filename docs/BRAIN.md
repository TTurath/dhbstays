# The Brain — four divisions, shared services

The owner talks to one front door, `/brain`. It decides which division a request belongs to and hands it
to the right agent. Everything else (design, motion, office, inventory, tech) is a shared service any
division can call.

```
                                   /brain  (router)
        ┌──────────────┬───────────────┬───────────────┬────────────────┐
   DHB Stays       Cairo Uni ·       Mostaqbal Watan    Gold & Bitcoin
   (hotel)         Agriculture       party office       trading desk
   hospitality-ops study-coach       party-office       market-analyst
   /dhb-today      /study            /party-desk        /market-brief
   /guest-reply
   /dhb-weekly
        └──────────────┴───────┬───────┴───────────────┴────────────────┘
                     Shared services
   Design & motion: graphic-designer, motion-designer (/motion)
   Office & stores: office-admin (/archive), inventory-keeper (/inventory)
   Tech & growth:   engineering, quality and growth agents (/kickoff, /ship …)
```

| Division | Agent | Skill | Safety line |
|---|---|---|---|
| DHB Stays (hotel) | `hospitality-ops` | /dhb-today, /guest-reply, /dhb-weekly | Drafts only; never change rates, availability or the website without OK |
| Cairo University — Agriculture | `study-coach` | /study | Learn from the owner's material; no invented facts; academic honesty |
| Mostaqbal Watan party office | `party-office` | /party-desk, /party-design | Drafts only; member data never in git; factual, no public political messaging |
| Gold & Bitcoin trading | `market-analyst` | /market-brief | Research only; never trades or moves money; not financial advice |
| Design | `graphic-designer` | Canva / Figma / Adobe skills, /party-design | Licensed assets; exact names, dates and prices |
| Motion graphics | `motion-designer` | /motion, /reel | Storyboard before long renders; Arabic animated by word |
| Office & archive | `office-admin` | /archive | Never deletes; logs every move |
| Inventory & warehouse | `inventory-keeper` | /inventory | Never orders or pays; purchase lists are drafts |
| Web research & scraping | `researcher` | /scrape | Public pages only; respects robots.txt; no logins; no personal data in git |

## Where the private material lives

This repository is **public**. It holds the agents, skills and structure only.

| What | Where |
|---|---|
| Chat index, decisions, divisions overview | Private Claude Doc «STRAK Brain — فهرس الشاتات والأقسام» |
| Guests, members, grades, balances, invoices | The owner's Google Drive / OneDrive / Notion, or `output/<division>/` (git-ignored) |
| Session grouping | Claude Code session tags: `dhb-stays`, `cairo-uni`, `party`, `trading`, `agency-tech`, `design` |

## Filing standard (all divisions)

```
<Division>/<Year>/<YYYY-MM-DD>_<topic>_<doc-type>_v<n>.<ext>
01_DHB-Stays · 02_Cairo-Uni · 03_Party · 04_Trading · 99_Inbox
```
Every archive folder has an `INDEX.xlsx`. See `office-admin`.
