# DHB STAYS - daily sales sheet + voucher covers
# Usage: python daily_sales.py <DD-MM folder> <Actual Arrival export.xls> [overrides.json]
#   -> dhb stays daily sales/Actual Arrival YYYY-MM-DD.xlsx + .png
#   -> <DD-MM>/PDF/<B|G>-NNN.pdf  (cover page + guest scans)
# overrides.json: {"B-207": {"rate": 65, "note": "..."}, ...}
import sys, re, json, datetime, pathlib, collections, subprocess, tempfile, os
import xlrd, openpyxl, pymupdf
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from copy import copy

ROOT = pathlib.Path(__file__).resolve().parents[2]
SALES = ROOT / "dhb stays daily sales"
EGP_PER_USD = 53.8
COLORS = {"agoda": "C9A0DC", "airbnb.com": "FF7C80", "booking.com": "6FA8F5",
          "individual": "FFD04D", "trip.com": "92D36E", "expedia": "F4B183", "expedia.com": "F4B183"}
GREY, NOTE = "BFBFBF", "F2F2F2"
LUXURY = {"B-307", "B-308", "B-309"} | {f"B-5{n:02d}" for n in range(4, 12)}  # B-504..B-511


def color(ch): return COLORS.get(ch.lower(), "D9D9D9")


def unit_code(s):
    m = re.search(r"([bgBG])\s*-?\s*(\d{3})", s)
    return f"{m.group(1).upper()}-{m.group(2)}" if m else None


def parse_export(path):
    s = xlrd.open_workbook(path).sheet_by_index(0)
    hdr = next(r for r in range(s.nrows) if s.cell_value(r, 0) == "Id")
    cols = {str(v).strip(): i for i, v in enumerate(s.row_values(hdr))}
    period = next(str(s.cell_value(r, 2)) for r in range(hdr) if "To" in str(s.cell_value(r, 2)))
    day = datetime.date.fromisoformat(period[:10])
    user = str(s.cell_value(0, 4)).strip()
    rows = []
    for r in range(hdr + 1, s.nrows):
        v = s.row_values(r)
        if not isinstance(v[0], float) or not str(v[2]).strip():
            continue
        arr = datetime.date.fromisoformat(str(v[cols["Arrival"]])[:10])
        dep = datetime.date.fromisoformat(str(v[cols["Departure"]])[:10])
        rate = v[cols["Rate"]] if "Rate" in cols else None
        rows.append(dict(type=str(v[2]).strip(), unit=unit_code(str(v[2])), guest=str(v[3]).strip(),
                         channel=str(v[cols["Channel"]]).strip(), arr=arr, dep=dep,
                         nights=(dep - arr).days, rate=rate, pms_rate=rate,
                         rate_code=str(v[cols["Rate Code"]]).strip() if "Rate Code" in cols else "",
                         voucher=str(v[cols["Voucher no"]]).strip(), note="", flags=[]))
    return day, user, rows


def parse_staff_pdf(path):
    """Fallback when there is no PMS .xls: read the staff's Excel-printed Actual Arrival PDF."""
    d = pymupdf.open(path); lines = collections.defaultdict(list)
    for w in d[0].get_text("words"): lines[round(w[1])].append((w[0], w[4]))
    day = user = None; channel = None; rows = []
    for y in sorted(lines):
        t = [w for _, w in sorted(lines[y])]; txt = " ".join(t)
        m = re.search(r"([A-Z][a-z]+day), ([A-Z][a-z]+ \d+, \d{4})", txt)
        if m: day = datetime.datetime.strptime(m.group(2), "%B %d, %Y").date(); continue
        if t[:2] == ["DHB", "STAYS"] and len(t) > 2: user = t[-1]; continue
        tc = [w for w in t if w != "م"]  # channel title can share a line with the "م" header cell
        if len(tc) == 1 and tc[0].lower() in COLORS: channel = tc[0]; continue
        if not user and len(t) == 1 and re.fullmatch(r"[A-Za-z]+[-._][A-Za-z]+", t[0]): user = t[0]; continue  # e.g. Mhmd-Dhb on its own line
        if len(t) >= 5 and t[0].isdigit() and t[-1].startswith("$") and t[-2].startswith("$") and unit_code(txt):
            nights = int(t[-3]); rate = float(t[-2].strip("$").replace(",", ""))
            total = float(t[-1].strip("$").replace(",", ""))
            if nights: rate = round(total / nights, 2)  # staff PDF shows rate to 1 decimal; total is closer to exact
            rows.append(dict(type=" ".join(t[1:-3]), unit=unit_code(txt), guest="", channel=channel,
                             arr=day, dep=day + datetime.timedelta(days=nights), nights=nights, rate=rate,
                             pms_rate=rate, rate_code="", voucher="-", note="", flags=[]))
    return day, user or "", rows


def apply_checks(rows, overrides):
    for r in rows:
        o = overrides.get(r["unit"], {}) if r["unit"] else {}
        if r["rate"] is not None and r["rate"] > 500 and "rate" not in o:
            r["rate"] = round(r["rate"] / EGP_PER_USD, 2)
            r["flags"].append(f"السعر في السيستم بالجنيه {r['pms_rate']:,.0f} ج - اتحول لـ {r['rate']}$")
            r["sheet_note"] = f"السعر في السيستم متسجل بالجنيه {r['pms_rate']:,.0f} ج/ليلة - اتحسب {r['rate']}$ (÷ {EGP_PER_USD})"
        if r["rate"] is not None and r["pms_rate"] > 500 and "rate" in o:
            r["flags"].append(f"السعر في السيستم بالجنيه {r['pms_rate']:,.0f} ج (= {r['pms_rate']/EGP_PER_USD:.2f}$) - اتحسب {o['rate']}$")
        if "rate" in o: r["rate"] = o["rate"]
        if r["unit"] in LUXURY and not r["type"].upper().startswith("LUXURY"):
            r["type"] = f"LUXURY STUDIO {r['unit']}"  # units master 30-11: 11 luxury studios in building B
        if o.get("channel"): r["channel"] = o["channel"]  # PMS channel wrong, e.g. cash -> airbnb.com (sheet + cover)
        if o.get("type"): r["type"] = o["type"]  # e.g. "LUXURY STUDIO B-507" when staff/PMS type is wrong or missing
        if o.get("note"): r["note"] = o["note"]  # sheet + cover
        if o.get("sheet_note"): r["sheet_note"] = o["sheet_note"]  # sheet only
        if o.get("cover_note"): r["cover_note"] = o["cover_note"]  # cover only
        if o.get("cover_channel"): r["cover_channel"] = o["cover_channel"]  # cover only, e.g. "trip.com — Ro Rate B2B"
        if "cover_rate" in o: r["cover_rate"] = o["cover_rate"]  # cover only; sheet keeps r["rate"]
        ch, rc = r["channel"].lower().replace(".com", ""), r["rate_code"].lower().replace(".com", "")
        if rc and rc not in ("base",) and rc not in ch and ch not in rc:
            r["flags"].append(f"القناة {r['channel']} لكن Rate Code = {r['rate_code']}")
        if r["channel"].lower() != "individual" and not r["voucher"]:
            r["flags"].append("حجز OTA من غير رقم فاوتشر")
    return rows


# ---------------------------------------------------------------- Excel
thin = Side(style="thin", color="000000")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
USD = '_("$"* #,##0.00_);_("$"* (#,##0.00);_("$"* "-"??_);_(@_)'


def cell(ws, ref, value=None, fill=None, bold=True, size=12, h="center", fmt=None):
    c = ws[ref]
    if value is not None: c.value = value
    c.font = Font(name="Roboto", size=size, bold=bold)
    c.alignment = Alignment(horizontal=h, vertical="center", wrap_text=True)
    c.border = BOX
    if fill: c.fill = PatternFill("solid", fgColor=fill)
    if fmt: c.number_format = fmt
    return c


def build_xlsx(day, user, rows, out):
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Actual Arrival"
    wb_ = max([20] + [round(len(r["type"]) * 1.25) + 2 for r in rows])  # widen Type col for long names (LUXURY STUDIO B-507)
    for col, w in zip("ABCDE", (9, wb_, 16, 16, 19)): ws.column_dimensions[col].width = w
    ws.merge_cells("A1:C1"); ws.merge_cells("D1:E1"); ws.merge_cells("A2:C2"); ws.merge_cells("D2:E2")
    for ref in ("A1", "B1", "C1", "D1", "E1", "A2", "B2", "C2", "D2", "E2"): cell(ws, ref)
    ws["A1"] = "DHB STAYS"; ws["D1"] = user; ws["A2"] = "Actual Arrival"
    ws["D2"] = datetime.datetime.combine(day, datetime.time()); ws["D2"].number_format = "dddd, mmmm d, yyyy"
    groups = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: (r["channel"].lower(), r["type"].split()[-1])):
        groups.setdefault(r["channel"], []).append(r)
    row, serial, subs = 4, 0, []
    for ch, items in groups.items():
        fill = color(ch)
        ws.row_dimensions[row].height = 32
        for col, t in zip("ABCDE", ("Serial", "Type", "Total Nights", "Rate", "Total Accommodation")):
            cell(ws, f"{col}{row}", t, GREY)
        row += 1
        ws.merge_cells(f"A{row}:E{row}")
        for col in "ABCDE": cell(ws, f"{col}{row}", fill=fill)
        ws[f"A{row}"] = ch; row += 1
        first = row
        for r in items:
            serial += 1
            for col, v, fmt in (("A", serial, None), ("B", r["type"], None), ("C", r["nights"], None),
                                ("D", r["rate"], USD), ("E", f"=C{row}*D{row}", USD)):
                cell(ws, f"{col}{row}", v, fill, fmt=fmt)
            row += 1
            for text in (r["note"], r.get("sheet_note")):
                if not text: continue
                ws.merge_cells(f"A{row}:E{row}"); ws.row_dimensions[row].height = 30
                for col in "ABCDE": cell(ws, f"{col}{row}", fill=NOTE, bold=False, size=11, h="right")
                ws[f"A{row}"] = "ملحوظة: " + text if not text.startswith("ملحوظة") else text
                row += 1
        last = row - 1
        for col, v, fmt in (("A", "-", None), ("B", "-", None), ("C", f"=SUM(C{first}:C{last})", None),
                            ("D", "-", None), ("E", f"=SUM(E{first}:E{last})", USD)):
            cell(ws, f"{col}{row}", v, GREY, fmt=fmt)
        subs.append((first, last, row)); row += 3
    foot = [("=" + "+".join(f"COUNT(A{f}:A{l})" for f, l, _ in subs), "إجمالي الحجوزات:", None),
            ("=" + "+".join(f"C{s}" for *_, s in subs), "إجمالي الليالي المباعة:", None),
            ("=" + "+".join(f"E{s}" for *_, s in subs), "صافي الدخل:", USD)]
    for v, label, fmt in foot:
        ws.merge_cells(f"A{row}:C{row}"); ws.merge_cells(f"D{row}:E{row}")
        for col in "ABCDE": cell(ws, f"{col}{row}", fill=GREY)
        ws[f"A{row}"] = v; ws[f"D{row}"] = label; ws[f"D{row}"].alignment = Alignment(horizontal="right", vertical="center")
        if fmt: ws[f"A{row}"].number_format = fmt
        row += 1
    ws.print_area = f"A1:E{row - 1}"
    ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.sheet_view.showGridLines = False
    wb.save(out)


def sales_png(day, user, rows, png):
    """Same look as the Excel sheet, drawn directly (Excel PDF export needs an online printer)."""
    W = (9, 20, 16, 16, 19); X = [0]
    for w in W: X.append(X[-1] + w * 7.9)
    doc = pymupdf.open(); H = 60 + 40 * (len(rows) * 2 + 40)
    p = doc.new_page(width=X[-1] + 2, height=H); y = 1

    def row(cells, h=26, fill=None, size=12, bold=True):
        nonlocal y
        for (c0, c1, txt, align) in cells:
            r = pymupdf.Rect(X[c0] + 1, y, X[c1] + 1, y + h)
            p.draw_rect(r, color=(0, 0, 0), fill=hexrgb(fill) if fill else None, width=.6)
            if txt != "":
                lines = 2 if len(str(txt)) > 24 and c1 - c0 == 1 else 1
                top = y + (h - size * 1.25 * lines) / 2 - 1
                text(p, pymupdf.Rect(r.x0 + 4, top, r.x1 - 4, y + h), str(txt), size, bold, align)
        y += h

    usd = lambda v: f"$ {v:,.2f}"
    row([(0, 3, "DHB STAYS", "center"), (3, 5, user, "center")])
    row([(0, 3, "Actual Arrival", "center"), (3, 5, day.strftime("%A, %B %d, %Y").replace(" 0", " "), "center")])
    groups = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: (r["channel"].lower(), r["type"].split()[-1])):
        groups.setdefault(r["channel"], []).append(r)
    serial = 0; tn = tv = 0
    for ch, items in groups.items():
        y += 26; fill = color(ch)
        row([(i, i + 1, t, "center") for i, t in enumerate(("Serial", "Type", "Total Nights", "Rate", "Total Accommodation"))], 36, GREY)
        row([(0, 5, ch, "center")], 26, fill)
        n = v = 0
        for r in items:
            serial += 1; tot = r["rate"] * r["nights"]; n += r["nights"]; v += tot
            row([(0, 1, serial, "center"), (1, 2, r["type"], "center"), (2, 3, r["nights"], "center"),
                 (3, 4, usd(r["rate"]), "right"), (4, 5, usd(tot), "right")], 26, fill)
            for t in (r["note"], r.get("sheet_note")):
                if t: row([(0, 5, f'<div dir="rtl">ملحوظة: {t}</div>', "right")], 30, NOTE, 11, False)
        row([(0, 1, "-", "center"), (1, 2, "-", "center"), (2, 3, n, "center"), (3, 4, "-", "center"), (4, 5, usd(v), "right")], 26, GREY)
        tn += n; tv += v
    y += 26
    for val, label in ((serial, "إجمالي الحجوزات:"), (tn, "إجمالي الليالي المباعة:"), (usd(tv), "صافي الدخل:")):
        row([(0, 3, val, "center"), (3, 5, f'<div dir="rtl">{label}</div>', "right")], 26, GREY)
    pix = p.get_pixmap(dpi=100, clip=pymupdf.Rect(0, 0, X[-1] + 2, y + 1))
    pix.save(str(png)); doc.close()


def xlsx_to_png(xlsx, png):
    pdf = pathlib.Path(tempfile.gettempdir()) / (pathlib.Path(xlsx).stem + ".pdf")
    ps = (f"$x=New-Object -ComObject Excel.Application;$x.DisplayAlerts=$false;"
          f"$w=$x.Workbooks.Open('{xlsx}');$w.ExportAsFixedFormat(0,'{pdf}');$w.Close($false);$x.Quit()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    doc = pymupdf.open(pdf)
    pages = [p.get_pixmap(dpi=110) for p in doc]
    from PIL import Image, ImageChops
    imgs = [Image.frombytes("RGB", (p.width, p.height), p.samples) for p in pages]
    crops = []
    for im in imgs:
        bbox = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
        if bbox: crops.append(im.crop(bbox))
    W = max(c.width for c in crops); H = sum(c.height for c in crops)
    out = Image.new("RGB", (W, H), "white"); y = 0
    for c in crops: out.paste(c, (0, y)); y += c.height
    out.save(png); doc.close(); os.remove(pdf)


# ---------------------------------------------------------------- covers
CSS = """@font-face {font-family: ar; src: url(arial.ttf);} @font-face {font-family: ar; src: url(arialbd.ttf); font-weight: bold;}
* {font-family: ar;} """


def text(page, rect, html, size, bold=False, align="center", color="#000"):
    w = "bold" if bold else "normal"
    page.insert_htmlbox(rect, f'<div style="font-size:{size}px;font-weight:{w};text-align:{align};color:{color}">{html}</div>',
                        css=CSS, archive=pymupdf.Archive("C:/Windows/Fonts"))


def hexrgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def cover(doc, day, r):
    p = doc.new_page(width=612, height=792); fill = hexrgb(color(r["channel"]))
    text(p, pymupdf.Rect(60, 55, 552, 95), "DHB STAYS", 30, True)
    text(p, pymupdf.Rect(60, 98, 552, 120), day.strftime("%A, %B %d, %Y").replace(" 0", " "), 14, color="#555")
    box = pymupdf.Rect(60, 140, 552, 225); p.draw_rect(box, color=(0, 0, 0), fill=fill, width=1.5)
    text(p, pymupdf.Rect(60, 160, 552, 215), r["type"], 40, True)
    rate = r.get("cover_rate", r["rate"]); total = rate * r["nights"]
    lines = [("Channel", r.get("cover_channel", r["channel"])), ("Arrival", r["arr"].strftime("%d/%m/%Y")),
             ("Departure", r["dep"].strftime("%d/%m/%Y")), ("Total Nights", str(r["nights"])),
             ("Rate / Night", f"$ {rate:,.2f}")]
    y, x0, xm, x1, h = 255, 100, 270, 512, 35
    for k, v in lines:
        p.draw_rect(pymupdf.Rect(x0, y, xm, y + h), color=(0, 0, 0), fill=(.95, .95, .95), width=.8)
        p.draw_rect(pymupdf.Rect(xm, y, x1, y + h), color=(0, 0, 0), width=.8)
        text(p, pymupdf.Rect(x0 + 8, y + 9, xm, y + h), k, 14, True, "left")
        text(p, pymupdf.Rect(xm, y + 8, x1, y + h), v, 15, True)
        y += h
    y += 6
    p.draw_rect(pymupdf.Rect(x0, y, xm, y + 45), color=(0, 0, 0), fill=(.85, .85, .85), width=1.5)
    p.draw_rect(pymupdf.Rect(xm, y, x1, y + 45), color=(0, 0, 0), fill=fill, width=1.5)
    text(p, pymupdf.Rect(x0 + 8, y + 12, xm, y + 45), "Total", 18, True, "left")
    text(p, pymupdf.Rect(xm, y + 9, x1, y + 45), f"$ {total:,.2f}", 24, True)
    note = r.get("cover_note") or r["note"]
    if note:
        y += 65
        p.draw_rect(pymupdf.Rect(x0 - 20, y, x1 + 20, y + 52), color=(.6, .6, .6), fill=(.95, .95, .95), width=.8)
        text(p, pymupdf.Rect(x0 - 10, y + 8, x1 + 10, y + 50), f'<div dir="rtl">ملحوظة: {note}</div>', 13, align="right")


def add_scans(doc, src, pages=None):
    s = src if isinstance(src, pymupdf.Document) else pymupdf.open(src)
    for i, sp in enumerate(s):
        if pages is not None and i not in pages: continue
        pix = sp.get_pixmap(dpi=150)
        page = doc.new_page(width=sp.rect.width, height=sp.rect.height)
        page.insert_image(page.rect, stream=pix.tobytes("jpeg", jpg_quality=75))
    s.close()


def scans_for(folder, alias=None):
    """Voucher scans anywhere under the day folder (incl. WhatsApp subfolders), except the PDF/ output.
    alias: {"B-603": "B-602"} for files saved under the wrong unit."""
    out = collections.defaultdict(list); alias = alias or {}
    for f in sorted(folder.rglob("*")):
        if "PDF" in f.relative_to(folder).parts[:-1]: continue
        if f.is_file() and f.suffix.lower() in (".pdf", ".bmp", ".jpg", ".jpeg", ".png") and not f.name.lower().startswith("actual"):
            u = alias.get(f.name) or unit_code(f.stem)  # alias may also map an exact file name -> unit
            if u: out[alias.get(u, u)].append(f)
    return out


def build_covers(folder, day, rows, alias=None, page_sel=None, only=None):
    page_sel = page_sel or {}
    outdir = folder / "PDF"; outdir.mkdir(exist_ok=True)
    scans = scans_for(folder, alias); done = []
    for r in rows:
        if only and r["unit"] not in only: done.append(r["unit"]); continue
        doc = pymupdf.open(); cover(doc, day, r)
        for f in scans.get(r["unit"], []):
            if f.suffix.lower() == ".pdf": add_scans(doc, f, page_sel.get(f.name))
            else:
                img = pymupdf.open(f); pdf = pymupdf.open("pdf", img.convert_to_pdf()); add_scans(doc, pdf)
        doc.save(outdir / f"{r['unit']}.pdf", garbage=4, deflate=True); done.append(r["unit"])
    missing_scan = [r["unit"] for r in rows if r["unit"] not in scans]
    no_arrival = [u for u in scans if u not in done]
    return done, missing_scan, no_arrival


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    covers_only = "--covers-only" in sys.argv  # staff already made the sales sheet: build covers only
    opts = [a for a in sys.argv[1:] if a.startswith("--only=")]
    args = [a for a in sys.argv[1:] if a not in opts and a != "--covers-only"]
    only = set(opts[0][7:].split(",")) if opts else None  # --only=G-201,B-307 : rebuild just these covers
    folder = ROOT / args[0]; export = pathlib.Path(args[1])
    overrides = json.loads(pathlib.Path(args[2]).read_text(encoding="utf-8")) if len(args) > 2 else {}
    day, user, rows = parse_staff_pdf(export) if export.suffix.lower() == ".pdf" else parse_export(export)
    for a in overrides.get("_add", []):  # bookings not in the PMS export yet
        arr = datetime.date.fromisoformat(a.get("arrival", day.isoformat())); dep = arr + datetime.timedelta(days=a["nights"])
        rows.append(dict(type=a["type"], unit=unit_code(a["type"]), guest="", channel=a.get("channel", "Individual"),
                         arr=arr, dep=dep, nights=a["nights"], rate=a["rate"], pms_rate=a["rate"], rate_code="",
                         voucher="", note=a.get("note", ""), flags=["مضاف يدوي - مش في السيستم"]))
        if a.get("sheet_note"): rows[-1]["sheet_note"] = a["sheet_note"]
    apply_checks(rows, overrides)
    if not covers_only:
        xlsx = SALES / f"Actual Arrival {day.isoformat()}.xlsx"
        build_xlsx(day, user, rows, xlsx)
        sales_png(day, user, rows, SALES / f"Actual Arrival {day.isoformat()}.png")
        import shutil
        for ext in (".xlsx", ".png"):  # copy into the day folder too
            shutil.copy2(SALES / f"Actual Arrival {day.isoformat()}{ext}", folder / f"Actual Arrival {day.isoformat()}{ext}")
    alias = overrides.get("_scan_alias", {})
    done, missing, extra = build_covers(folder, day, rows, alias, overrides.get("_scan_pages"), only) if scans_for(folder) else ([], "no scans yet - covers skipped", [])
    print("day", day, "bookings", len(rows), "nights", sum(r["nights"] for r in rows),
          "USD", round(sum(r["rate"] * r["nights"] for r in rows), 2))
    for r in rows:
        print(f'{r["channel"]:12} {r["type"]:14} n={r["nights"]} rate={r["rate"]} pms={r["pms_rate"]} {r["flags"]}')
    print("covers", len(done), "| arrival without scan:", missing, "| scan without arrival:", extra)
