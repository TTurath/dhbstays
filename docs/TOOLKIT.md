# Open-source toolkit

What the agents use to read, write, convert, organize, archive, analyse and animate. Everything here is
open source and free. Install it all with:

```bash
scripts/setup-toolkit.sh            # system tools (apt/brew) + Python libs in .venv-toolkit
scripts/setup-toolkit.sh --no-system   # Python libs only
```

On Windows (the owner's laptop), in PowerShell inside the repo:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-toolkit.ps1            # winget: FFmpeg, Tesseract, Pandoc, ImageMagick + Python libs
powershell -ExecutionPolicy Bypass -File scripts\setup-toolkit.ps1 -NoSystem  # Python libs only
```

Tested on 2026-12-09 (Ubuntu 24.04, Python 3.13): every library imports, Arabic Word → Markdown and
Arabic + English OCR work.

## Installed by the script

| Area | System tools | Python libraries (`tools/requirements.txt`) |
|---|---|---|
| Office documents | LibreOffice (headless convert), Pandoc | python-docx, openpyxl, xlsxwriter, python-pptx, markitdown, reportlab, arabic-reshaper, python-bidi |
| PDF and scans | Tesseract (ara + eng), OCRmyPDF, qpdf, Ghostscript, Poppler (`pdftotext`) | pypdf, pdfplumber |
| Files and archive | 7-Zip, rclone (Drive/OneDrive/Dropbox sync), ExifTool, libmagic | python-magic, Pillow, pillow-heif, Send2Trash |
| Data and inventory | — | pandas, DuckDB, PyArrow, gspread |
| Charts and reports | — | matplotlib, Plotly, Jinja2 |
| Media | FFmpeg, ImageMagick, Noto fonts | — |
| Markets (read-only) | — | ccxt (public market data), yfinance, pandas-ta-classic |
| Study | — | genanki (Anki decks) |
| Web scraping (`/scrape`) | Headless Chromium (Playwright) | requests, httpx, BeautifulSoup, lxml, trafilatura, feedparser, playwright — helper `tools/scrape/fetch.py` |
| Video editing and reels (`/reel`, `tools/requirements-media.txt`) | FFmpeg | `tools/media/reel.py` (trim, join, 9:16/4:5/1:1/16:9, captions, music ducking, loudness), faster-whisper (offline Arabic/English captions), PySceneDetect, imageio-ffmpeg, ffmpeg-python, pyloudnorm, noisereduce, soundfile; caption font Noto Sans Arabic Bold (OFL) in `tools/media/fonts` |
| Graphics (`tools/requirements-media.txt`) | — | rembg (offline background removal), svglib, colorthief |
| Design and photos (`/party-design`) | Cairo + Tajawal fonts (OFL, in `tools/design/party/fonts`) | opencv-python-headless (straighten, upscale), qrcode — `tools/design/party/` |

## Plugins (Claude Code) per area

| Area | Plugins / skills |
|---|---|
| Documents | `document-skills` (docx, xlsx, pptx, pdf), `duckdb-skills` |
| Design | `canva`, `figma`, `adobe-for-creativity`, `miro` |
| Motion | `hyperframes` (HTML + GSAP → MP4), Canva video, Figma motion |
| Websites | `hostinger`, `frontend-design`, `playwright`, `context7` |
| Knowledge | `notion`, `learn-with-coursera` |
| Monitoring | `datadog` |

## Bigger open-source systems (install only when a division outgrows sheets)

| Need | Project | Notes |
|---|---|---|
| Full ERP with Arabic, stock, purchasing, accounting | [ERPNext](https://github.com/frappe/erpnext) | GPL-3.0; self-host or Frappe Cloud |
| Stock and parts | [InvenTree](https://github.com/inventree/InvenTree) | MIT; Python/Django |
| IT and hotel assets | [Snipe-IT](https://github.com/snipe/snipe-it) | AGPL-3.0 |
| Document archive with OCR and search | [Paperless-ngx](https://github.com/paperless-ngx/paperless-ngx) | GPL-3.0; Arabic OCR via Tesseract |
| File sync and sharing | [Nextcloud](https://github.com/nextcloud/server) | AGPL-3.0 |
| Design (Figma alternative) | [Penpot](https://github.com/penpot/penpot) | MPL-2.0 |
| Vector / raster | Inkscape, GIMP, Krita | GPL |
| Motion in code | [Remotion](https://github.com/remotion-dev/remotion), [Motion Canvas](https://github.com/motion-canvas/motion-canvas), [Lottie](https://github.com/airbnb/lottie-web), [Manim](https://github.com/ManimCommunity/manim), Blender | Remotion needs a company licence above 3 people |
| Notes and study | Obsidian (free, not OSS), [Anki](https://github.com/ankitects/anki), [Zotero](https://github.com/zotero/zotero) | |
| WordPress from the terminal | [WP-CLI](https://github.com/wp-cli/wp-cli) | For dhbstays.net, with the owner's OK |
