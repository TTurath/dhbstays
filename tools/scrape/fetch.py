#!/usr/bin/env python3
"""Fetch a public web page and save its main text, links and tables.

Usage:
  .venv-toolkit/bin/python tools/scrape/fetch.py URL [--browser] [--out output/scrape]
  .venv-toolkit/bin/python tools/scrape/fetch.py --selftest

--browser renders the page in headless Chromium (Playwright) for sites that need JavaScript.
Output goes to output/scrape/<host>_<timestamp>/ (git-ignored): page.html, text.md, links.json,
tables/*.xlsx. Respects robots.txt; public pages only, no logins.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.robotparser
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (compatible; agency-research-bot/1.0)"


def allowed_by_robots(url: str) -> bool:
    parts = urlparse(url)
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(f"{parts.scheme}://{parts.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        return True  # no robots.txt reachable: treat as allowed
    return rp.can_fetch(UA, url)


def get_html(url: str, browser: bool) -> str:
    if browser:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(user_agent=UA)
            page.goto(url, wait_until="networkidle", timeout=60000)
            html = page.content()
            b.close()
            return html
    import httpx

    r = httpx.get(url, headers={"User-Agent": UA}, follow_redirects=True, timeout=30)
    r.raise_for_status()
    return r.text


def extract(html: str, base_url: str) -> dict:
    import trafilatura
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(strip=True) if soup.title else ""
    text = trafilatura.extract(html, output_format="markdown", include_tables=True) or soup.get_text("\n", strip=True)
    links = []
    for a in soup.find_all("a", href=True):
        links.append({"text": a.get_text(" ", strip=True), "href": urljoin(base_url, a["href"])})
    tables = []
    try:
        import pandas as pd
        from io import StringIO

        tables = pd.read_html(StringIO(html), flavor="lxml")
    except ValueError:
        pass  # no tables on the page
    return {"title": title, "text": text, "links": links, "tables": tables}


def save(data: dict, html: str, url: str, out_root: Path) -> Path:
    host = urlparse(url).netloc.replace(":", "_") or "local"
    out = out_root / f"{host}_{datetime.now():%Y%m%d-%H%M%S}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "page.html").write_text(html, encoding="utf-8")
    (out / "text.md").write_text(f"# {data['title']}\n\nSource: {url}\n\n{data['text']}\n", encoding="utf-8")
    (out / "links.json").write_text(json.dumps(data["links"], ensure_ascii=False, indent=1), encoding="utf-8")
    if data["tables"]:
        (out / "tables").mkdir(exist_ok=True)
        for i, t in enumerate(data["tables"], 1):
            t.to_excel(out / "tables" / f"table-{i}.xlsx", index=False)
    return out


def selftest() -> int:
    html = """<html><head><title>اختبار</title></head><body><article><h1>عنوان</h1>
    <p>هذه فقرة تجريبية طويلة بما يكفي ليستخرجها المحلل كنص رئيسي للصفحة.</p>
    <a href="/about">عن</a><table><tr><th>البند</th><th>السعر</th></tr><tr><td>غرفة</td><td>45</td></tr></table>
    </article></body></html>"""
    d = extract(html, "https://example.com/x")
    assert d["title"] == "اختبار", d["title"]
    assert "فقرة تجريبية" in d["text"], d["text"]
    assert d["links"][0]["href"] == "https://example.com/about"
    assert len(d["tables"]) == 1 and list(d["tables"][0].columns) == ["البند", "السعر"]
    print("selftest OK")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", nargs="?")
    ap.add_argument("--browser", action="store_true", help="render with headless Chromium")
    ap.add_argument("--out", default="output/scrape")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.url:
        ap.error("URL is required")
    if not allowed_by_robots(a.url):
        print(f"robots.txt disallows {a.url}; not fetching.", file=sys.stderr)
        return 2
    html = get_html(a.url, a.browser)
    data = extract(html, a.url)
    out = save(data, html, a.url, Path(a.out))
    print(f"{data['title']!r}: {len(data['text'])} chars, {len(data['links'])} links, {len(data['tables'])} tables -> {out}")
    time.sleep(1)  # be polite when called in a loop
    return 0


if __name__ == "__main__":
    sys.exit(main())
