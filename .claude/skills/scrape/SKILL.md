---
name: scrape
description: Pulls data from public web pages — text, links, tables, prices, listings, news — into Markdown/Excel with the open-source scraping toolkit (httpx, BeautifulSoup, trafilatura, Playwright for JavaScript sites). Public pages only, no logins. Use for "اسحب بيانات من موقع", competitor prices, lists or tables from a site.
argument-hint: "[url(s)] [what to pull]"
---
# Scrape public pages

Request: $ARGUMENTS

Run it yourself (or hand it to `researcher` for many sites):

1. Toolkit: `scripts/setup-toolkit.sh --no-system` once (Python libs + headless Chromium in `.venv-toolkit`).
2. One page: `.venv-toolkit/bin/python tools/scrape/fetch.py URL` — saves `page.html`, `text.md`,
   `links.json` and every HTML table as `.xlsx` under `output/scrape/<host>_<time>/` (git-ignored).
   Add `--browser` when the page is empty without JavaScript.
3. Many pages or a specific field (price, name, date): write a short script in `output/scrape/` with
   httpx + BeautifulSoup (or Playwright for JS), one request per second at most, and save a tidy
   `.xlsx` with a `source_url` and `fetched_at` column.
4. Rules:
   - Public pages only. No logins, paywalls, CAPTCHAs, or the owner's own accounts (use the connectors
     for Gmail, Drive, OTAs). `fetch.py` refuses pages that `robots.txt` disallows — do not bypass it.
   - No personal data (names, phones, IDs) in git or in the reply; keep it in `output/`.
   - Prices and facts carry the source URL and the time fetched.
5. Reply with what was pulled, row counts, the file paths and anything that failed and why.
