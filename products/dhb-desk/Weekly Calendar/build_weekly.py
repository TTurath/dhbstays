# DHB Stays - weekly unit calendar
# One month grid per unit (STUDIO -> LUXURY STUDIO -> 1BR -> 2BR), the chosen week highlighted inside it.
#   red = sold night (actual net from the booking), green = available (target net), grey + strike = past night not sold.
# Usage:
#   python -I -X utf8 build_weekly.py [--asof YYYY-MM-DD] [--week YYYY-MM-DD] [--label TEXT] [--no-pdf] EXPORT [EXPORT ...]
#   EXPORT = Kwentra exports (.xls/.xlsx): Guest Inhouse, Expected Arrival, Actual Arrival, reservation lists...
#            and/or "Occupancy By Room Type" (.xls) for sold flags without booking detail.
# Output: out/DHB Weekly Calendar <week start>.html (+ .pdf)
import argparse, base64, calendar, collections, csv, datetime as dt, html, json, pathlib, re, statistics, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
D = dt.date.fromisoformat
DAY = dt.timedelta(days=1)
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
DAYS_AR = ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"]  # Sunday first


def code_of(s):
    m = re.search(r"([BGbg])\s*-?\s*(\d{3})", str(s))
    return f"{m.group(1).upper()}-{m.group(2)}" if m else None


def ar_date(d, year=False):
    return f"{d.day} {MONTHS_AR[d.month - 1]}" + (f" {d.year}" if year else "")


# ---------- units ----------
def load_units():
    import openpyxl
    ws = openpyxl.load_workbook(ROOT / "DHB Units Database" / "DHB Units Master.xlsx", data_only=True).worksheets[0]
    units = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] and r[1]:
            units.append(dict(code=str(r[0]).strip(), type=str(r[1]).strip(), building=r[2], floor=r[3], pax=r[4]))
    order = {t: i for i, t in enumerate(CFG["type_order"])}
    units.sort(key=lambda u: (order.get(u["type"], 9), u["code"]))
    return units


# ---------- rates ----------
def load_rate_csv(path):
    m = collections.defaultdict(dict)
    p = HERE / path
    if not p.exists():
        return m
    for r in list(csv.reader(open(p, encoding="utf-8-sig")))[1:]:
        if not r or not r[0].strip():
            continue
        u = code_of(r[0])
        a, b, price = D(r[1]), D(r[2]), float(r[4] or 0)
        d = a
        while d <= b:
            m[u][d] = price
            d += DAY
    return m


class Rates:
    def __init__(self):
        self.ch = {k: load_rate_csv(v) for k, v in CFG["rate_files"].items()}
        self.base = self.ch.pop("base")

    def target(self, unit, utype, d, type_units):
        """Owner's net for an unsold night: Base.csv; after Base ends, scaled by Booking's price change."""
        if utype == "LUXURY STUDIO":
            vals = [self.target(u, "STUDIO", d, type_units) for u in type_units.get("STUDIO", [])]
            vals = [v for v in vals if v]
            return round(statistics.median(vals) * CFG["lux_net_ratio"], 1) if vals else None
        b = self.base.get(unit, {})
        if d in b:
            return b[d]
        if not b:
            return None
        bk = self.ch["booking"].get(unit, {})
        ref = max((x for x in b if x in bk and bk[x]), default=None)
        if ref and d in bk and bk[d]:
            return round(b[ref] * bk[d] / bk[ref], 1)
        return b[max(b)]

    def price(self, channel, unit, d):
        return self.ch.get(channel, {}).get(unit, {}).get(d)


# ---------- bookings ----------
def channel_key(name):
    n = str(name).strip().lower()
    for k, c in CFG["channels"].items():
        if any(x in n for x in c["match"]):
            return k
    return "cash"


def rows_from(path):
    p = pathlib.Path(path)
    if p.suffix.lower() == ".xls":
        import xlrd
        s = xlrd.open_workbook(p).sheet_by_index(0)
        return [s.row_values(r) for r in range(s.nrows)]
    import openpyxl
    ws = openpyxl.load_workbook(p, data_only=True).worksheets[0]
    return [list(r) for r in ws.iter_rows(values_only=True)]


def to_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v).strip()[:10]
    try:
        return D(s)
    except ValueError:
        return None


def room_no(v):
    """Kwentra room number: 1308 -> B-308, 2402 -> G-402."""
    s = str(v).split(".")[0].strip()
    return ("B" if s[0] == "1" else "G") + "-" + s[1:] if re.fullmatch(r"[12]\d{3}", s) else None


def cm_report(path):
    """SiteMinder reservations_summary_report.csv -> {channel reference: last row}."""
    last = {}
    for x in csv.DictReader(open(path, encoding="utf-8-sig")):
        last[x["Channel reference"].strip()] = x
    return last


def cm_rooms(path, kw_refs, unit_type, kw_stays=()):
    """Active channel-manager bookings whose reference is not in Kwentra -> one dict per booked room.
    Unit from the code in the room name, else None (type from config cm_room_types).
    rate = what Kwentra's 'Rate amount' would be per room-night: CM total / nights, split across rooms by type weight."""
    out = []
    for ref, x in cm_report(path).items():
        if x["Booking status"] == "Cancelled" or ref in kw_refs or ref in CFG.get("cm_skip_refs", {}):
            continue
        arr, dep = D(x["Check-in"]), D(x["Check-out"])
        n = (dep - arr).days
        if n <= 0:
            continue
        ch = channel_key(x["Channel"])
        tot = float(re.sub(r"[^\d.]", "", x["Total price"]) or 0)
        if not x["Total price"].strip().upper().startswith("USD"):
            tot = tot / CFG["egp_per_usd"]
        rooms = []
        for part in str(x["Room"]).split("\n"):
            m = re.match(r"\s*(\d+)\s*x\s*(.+)", part)
            if not m:
                continue
            name = m[2].split(" - ")[0].strip()
            unit = code_of(name)
            ut = unit_type.get(unit) if unit else CFG["cm_room_types"].get(name)
            rooms += [dict(name=name, unit=unit, utype=ut, guessed=not unit)] * int(m[1])
        if rooms and all(r["unit"] and (r["unit"], arr) in kw_stays for r in rooms):
            continue  # same unit + arrival already in Kwentra
        wsum = sum(CFG["type_weight"].get(r["utype"] or "STUDIO", 80) for r in rooms) or 1
        for k, r in enumerate(rooms):
            w = CFG["type_weight"].get(r["utype"] or "STUDIO", 80)
            rate = round(tot / n * w / wsum * CFG["cm_rate_factor"].get(ch, 1), 2)
            out.append(dict(id=f"CM{ref}#{k}", ref=ref, unit=r["unit"], utype=r["utype"], guessed=r["guessed"], room_name=r["name"],
                            rooms=len(rooms), arr=arr, dep=dep, channel=ch, channel_raw=x["Channel"], rate=rate, src="CM",
                            cm=True, booked=x["Booked-on date"][:10], delivery=x["Connectivity delivery"], status=x["Booking status"]))
    return out


def parse_export(path):
    """Returns ('bookings', list) or ('occupancy', {unit: {date: 0/1}}, asof)."""
    if pathlib.Path(path).suffix.lower() == ".csv":
        head = open(path, encoding="utf-8-sig").readline()
        return ("cm", path) if "Channel reference" in head else ("unknown", None)
    rows = rows_from(path)
    for i, r in enumerate(rows[:20]):
        cells = [str(x).strip() for x in r]
        if len(cells) > 2 and cells[1] == "Occ":  # Occupancy By Room Type
            names = rows[i - 1]
            cols = [(c, names[c]) for c in range(1, len(names), 2) if names[c] and names[c] != "Total"]
            occ = collections.defaultdict(dict)
            for rr in rows[i + 1:]:
                if str(rr[0]) == "Total":
                    break
                d = to_date(rr[0])
                if not d:
                    continue
                for c, n in cols:
                    occ[code_of(n)][d] = int(rr[c] or 0)
            return "occupancy", occ
        if "Arrival" in cells and "Departure" in cells:
            col = {c: j for j, c in enumerate(cells) if c}
            out = []
            for rr in rows[i + 1:]:
                try:
                    bid = rr[0]
                    float(bid)
                except (TypeError, ValueError):
                    continue
                unit = (code_of(rr[col["Room Type"]]) if "Room Type" in col else None) or code_of(rr[col.get("Type", 2)]) \
                    or code_of(rr[col.get("Room", 1)]) or room_no(rr[col.get("Room", 1)])
                arr, dep = to_date(rr[col["Arrival"]]), to_date(rr[col["Departure"]])
                state = str(rr[col["State"]]).strip().lower() if "State" in col else ""
                if state.startswith(("cancel", "no show", "no-show")):
                    continue
                if not (unit and arr and dep and dep > arr):
                    continue
                rate = rr[col["Rate amount"]] if "Rate amount" in col else (rr[col["Rate"]] if "Rate" in col else None)
                try:
                    rate = float(rate)
                except (TypeError, ValueError):
                    rate = None
                ref = str(rr[col["Voucher no"]] or "").split("_")[0].strip() if "Voucher no" in col else ""
                out.append(dict(id=str(bid).split(".")[0], ref=ref, unit=unit, arr=arr, dep=dep,
                                channel=channel_key(rr[col["Channel"]]) if "Channel" in col else "cash",
                                channel_raw=str(rr[col["Channel"]]).strip() if "Channel" in col else "",
                                rate=rate, src=pathlib.Path(path).name))
            return "bookings", out
    return "unknown", None


def net_of(b):
    if b["rate"] is None:
        return None
    r = b["rate"]
    if r > CFG["egp_threshold"]:
        r = r / CFG["egp_per_usd"]
    return round(r * CFG["channels"][b["channel"]]["net_factor"], 1)


def _days(a, b):
    return [a + DAY * i for i in range((b - a).days)]


def type_target(rates, utype, d, type_units):
    """Median target of a unit type (for bookings whose unit is not known)."""
    if utype == "LUXURY STUDIO":
        return rates.target(None, utype, d, type_units)
    v = [x for x in (rates.target(u, utype, d, type_units) for u in type_units.get(utype or "STUDIO", [])) if x]
    return round(statistics.median(v), 1) if v else None


# ---------- build ----------
def build(args):
    units = load_units()
    type_units = collections.defaultdict(list)
    for u in units:
        type_units[u["type"]].append(u["code"])
    rates = Rates()
    asof = D(args.asof) if args.asof else dt.date.today()
    wk = D(args.week) if args.week else asof
    w0 = wk - dt.timedelta(days=(wk.weekday() + 1) % 7)  # Sunday
    week = [w0 + DAY * i for i in range(7)]
    mid = w0 + DAY * 3
    m0 = mid.replace(day=1)
    m1 = mid.replace(day=calendar.monthrange(mid.year, mid.month)[1])
    g0 = m0 - dt.timedelta(days=(m0.weekday() + 1) % 7)
    g1 = m1 + dt.timedelta(days=(5 - m1.weekday()) % 7)

    files = sorted((pathlib.Path(f) for f in args.exports), key=lambda p: p.stat().st_mtime)
    bookings, occ_flags, used, cm_files = {}, collections.defaultdict(dict), [], []
    for f in files:
        kind, data = parse_export(f)
        used.append(f"{f.name} ({kind})")
        if kind == "bookings":
            for b in data:
                bookings[(b["id"], b["unit"])] = b  # later export wins
        elif kind == "occupancy":
            for u, m in data.items():
                occ_flags[u].update(m)
        elif kind == "cm":
            cm_files.append(data)
    night = collections.defaultdict(dict)  # unit -> date -> booking
    for b in sorted(bookings.values(), key=lambda b: b["arr"]):
        d = b["arr"]
        while d < b["dep"]:
            night[b["unit"]][d] = b
            d += DAY
    # channel-manager bookings missing from the Kwentra files: only on nights Kwentra left empty
    kw_refs = {b["ref"] for b in bookings.values() if b.get("ref")}
    kw_stays = {(b["unit"], b["arr"]) for b in bookings.values()}
    unit_type = {u["code"]: u["type"] for u in units}
    unassigned, clashes = [], []
    for f in cm_files:
        for b in cm_rooms(f, kw_refs, unit_type, kw_stays):
            if b["dep"] <= g0 or b["arr"] > g1:
                continue
            b["cmh"] = b["arr"] < asof  # arrived before as-of: may be in Kwentra as in-house/departed
            if not b["unit"] or b["unit"] not in unit_type:
                unassigned.append(b)
                continue
            d = b["arr"]
            while d < b["dep"]:
                if d in night[b["unit"]]:
                    clashes.append((b, d))
                else:
                    night[b["unit"]][d] = b
                d += DAY

    cards, totals = [], collections.defaultdict(lambda: collections.Counter())
    mix = collections.Counter()
    for u in units:
        code, ut = u["code"], u["type"]
        cells, st, wst = [], collections.Counter(), collections.Counter()
        d = g0
        while d <= g1:
            b = night[code].get(d)
            sold = bool(b) or occ_flags.get(code, {}).get(d) == 1
            state = "sold" if sold else ("past" if d < asof else "free")
            tgt = rates.target(code, ut, d, type_units)
            net = net_of(b) if b else None
            cell = dict(d=d, state=state, inm=(m0 <= d <= m1), wk=(d in week), today=(d == asof),
                        net=net if b else tgt, tag=CFG["channels"][b["channel"]]["tag"] if b else "",
                        est=(sold and not b) or (b is not None and net is None),
                        ci=bool(b and b["arr"] == d),
                        cm=bool(b and b.get("cm") and not b.get("cmh")), cmh=bool(b and b.get("cmh")))
            if b and net is None:
                cell["net"] = tgt
            cells.append(cell)
            if cell["inm"]:
                st[state] += 1
                st["ci"] += cell["ci"]
                if state == "sold":
                    st["net"] += cell["net"] or 0
                    mix[CFG["channels"][b["channel"]]["label"] if b else "غير معروف"] += 1
            if cell["wk"]:
                wst[state] += 1
            d += DAY
        nights = (m1 - m0).days + 1
        mk = {}
        fut = [c for c in cells if c["inm"] and c["d"] >= asof] or [c for c in cells if c["inm"]]
        for ch in CFG["markup_channels"]:
            r = [rates.price(ch, code, c["d"]) / c_t - 1 for c in fut
                 if rates.price(ch, code, c["d"]) and (c_t := rates.target(code, ut, c["d"], type_units))]
            mk[ch] = round(100 * statistics.mean(r)) if r else None
        cards.append(dict(u=u, cells=cells, st=st, wst=wst, nights=nights, mk=mk))
        t = totals[ut]
        t["units"] += 1
        t["nights"] += nights
        for k in ("sold", "past", "free", "ci", "net"):
            t[k] += st[k]
        for k in ("sold", "past", "free"):
            t["w_" + k] += wst[k]
    for b in unassigned:  # net + target for the cover table
        b["net"] = net_of(b)
        tg = [x for x in (type_target(rates, b["utype"], d, type_units) for d in _days(b["arr"], b["dep"])) if x]
        b["target"] = round(statistics.mean(tg), 1) if tg else None
        b["m_nights"] = sum(1 for d in _days(b["arr"], b["dep"]) if m0 <= d <= m1)
        # owner 2 Dec: count them with all sold nights -> into their type's totals (no unit card to draw them on)
        t = totals[b["utype"] or "STUDIO"]
        for d in _days(b["arr"], b["dep"]):
            if m0 <= d <= m1:
                t["sold"] += 1
                t["past" if d < asof else "free"] -= 1
                t["net"] += b["net"] or b["target"] or 0
                mix[CFG["channels"][b["channel"]]["label"]] += 1
            if d in week:
                t["w_sold"] += 1
                t["w_past" if d < asof else "w_free"] -= 1
        t["ci"] += int(m0 <= b["arr"] <= m1)
    ctx = dict(asof=asof, week=week, m0=m0, m1=m1, cards=cards, totals=totals, mix=mix, used=used,
               label=args.label, type_units=type_units, unassigned=unassigned, clashes=clashes,
               cm_nights=sum(1 for c in cards for x in c["cells"] if x["inm"] and (x["cm"] or x["cmh"])))
    return ctx


# ---------- render ----------
def font_face():
    out = []
    for w, f in ((400, "Tajawal-Regular.ttf"), (500, "Tajawal-Medium.ttf"), (700, "Tajawal-Bold.ttf")):
        b64 = base64.b64encode((ROOT / "Brand" / "Fonts" / f).read_bytes()).decode()
        out.append(f"@font-face{{font-family:'Tajawal';font-weight:{w};src:url(data:font/ttf;base64,{b64}) format('truetype')}}")
    return "\n".join(out)


def pct(a, b):
    return f"{round(100 * a / b)}%" if b else "—"


def money(v):
    return "—" if v is None else (f"{v:,.0f}" if v >= 100 else f"{v:.0f}")


def card_html(c, period):
    u, st, wst = c["u"], c["st"], c["wst"]
    rows = []
    for i in range(0, len(c["cells"]), 7):
        tds = []
        for x in c["cells"][i:i + 7]:
            cls = [x["state"]]
            for k in ("inm", "wk", "today", "ci", "est"):
                if x[k]:
                    cls.append(k)
            if not x["inm"]:
                cls.append("out")
            tag = f'<i class="tag">{x["tag"]}</i>' if x["tag"] else ""
            net = "$" + money(x["net"]) if x["net"] is not None else "—"
            tds.append(f'<td class="{" ".join(cls)}"><b class="dn">{x["d"].day}</b>{tag}<span class="nt">{net}</span></td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    mk = " ".join(f'<span><i>{CFG["channels"][k]["tag"]}</i> <b>{"+" + str(v) + "%" if v is not None else "—"}</b></span>'
                   for k, v in c["mk"].items())
    if all(v is None for v in c["mk"].values()):
        mk = '<span class="warn">مفيش أسعار رفع</span>'
    wk_n = sum(wst.values())
    return f'''<article class="card">
  <header><h3><span class="code">{u["code"]}</span><span class="ty">{CFG["type_ar"].get(u["type"], u["type"])}</span></h3></header>
  <dl class="stats">
    <div><dt>الإشغال</dt><dd>{pct(st["sold"], c["nights"])}</dd></div>
    <div><dt>مباعة</dt><dd>{st["sold"]}</dd></div>
    <div><dt>غير مباعة</dt><dd>{st["past"]}</dd></div>
    <div><dt>متبقية للبيع</dt><dd>{st["free"]}</dd></div>
    <div><dt>شيك إن</dt><dd>{st["ci"]}</dd></div>
    <div class="wkchip"><dt>الأسبوع</dt><dd>{pct(wst["sold"], wk_n)}</dd></div>
  </dl>
  <table class="cal"><thead><tr>{"".join(f"<th>{n}</th>" for n in DAYS_AR)}</tr></thead><tbody>{"".join(rows)}</tbody></table>
  <footer class="mk"><span class="mkh">فوق الصافي</span> {mk}</footer>
</article>'''


def render(ctx):
    m0, m1, week, asof = ctx["m0"], ctx["m1"], ctx["week"], ctx["asof"]
    period = f'{MONTHS_AR[m0.month - 1]} {m0.year}'
    wk_txt = f'{ar_date(week[0])} – {ar_date(week[-1], True)}'
    # summary
    trs, G = [], collections.Counter()
    for t in CFG["type_order"]:
        x = ctx["totals"].get(t)
        if not x:
            continue
        G.update(x)
        wn = x["w_sold"] + x["w_past"] + x["w_free"]
        trs.append(f'<tr><th>{CFG["type_ar"][t]}</th><td>{x["units"]}</td><td>{pct(x["sold"], x["nights"])}</td><td>{x["sold"]}</td>'
                   f'<td>{x["past"]}</td><td>{x["free"]}</td><td>{x["ci"]}</td><td>{money(x["net"] / x["sold"]) if x["sold"] else "—"}</td>'
                   f'<td>{money(x["net"])}</td><td>{pct(x["w_sold"], wn)}</td></tr>')
    wn = G["w_sold"] + G["w_past"] + G["w_free"]
    trs.append(f'<tr class="tot"><th>الإجمالي</th><td>{G["units"]}</td><td>{pct(G["sold"], G["nights"])}</td><td>{G["sold"]}</td>'
               f'<td>{G["past"]}</td><td>{G["free"]}</td><td>{G["ci"]}</td><td>{money(G["net"] / G["sold"]) if G["sold"] else "—"}</td>'
               f'<td>{money(G["net"])}</td><td>{pct(G["w_sold"], wn)}</td></tr>')
    # markup by type
    mrows = []
    for t in CFG["type_order"]:
        cs = [c for c in ctx["cards"] if c["u"]["type"] == t]
        tds = []
        for ch in CFG["markup_channels"]:
            v = [c["mk"][ch] for c in cs if c["mk"][ch] is not None]
            tds.append(f'<td><span dir="ltr">{"+" + str(round(statistics.mean(v))) + "%" if v else "—"}</span></td>')
        mrows.append(f'<tr><th>{CFG["type_ar"][t]}</th>{"".join(tds)}</tr>')
    mix = " · ".join(f"{k} {v}" for k, v in ctx["mix"].most_common())
    rules = "".join(f'<li><b>{c["label"]}</b> {"✔" if c["verified"] else "⚠ لسه هيتأكد"} — {html.escape(c["rule"])}</li>'
                    for c in CFG["channels"].values())
    # pages: 6 cards per printed page, each type starts a page
    pages = []
    for t in CFG["type_order"]:
        cs = [c for c in ctx["cards"] if c["u"]["type"] == t]
        for i in range(0, len(cs), 6):
            chunk = cs[i:i + 6]
            head = f'<h2 class="sec">{CFG["type_ar"][t]} <small>{len(cs)} وحدة · {period}</small></h2>'
            pages.append(f'<section class="page">{head}<div class="grid">{"".join(card_html(c, period) for c in chunk)}</div></section>')
    label = f'<p class="demo">{html.escape(ctx["label"])}</p>' if ctx["label"] else ""
    # channel-manager bookings with no unit / clashing with Kwentra
    cmnote = ""
    ua = [b for b in ctx["unassigned"] if b["m_nights"]]
    if ua or ctx["clashes"]:
        rows_ = []
        groups = collections.OrderedDict()
        for b in sorted(ua, key=lambda b: (b["arr"], b["ref"])):
            groups.setdefault((b["ref"], b["room_name"]), []).append(b)
        for (ref, name), bs in groups.items():
            b = bs[0]
            ty = CFG["type_ar"].get(b["utype"], "؟") + (" (مرجّح)" if b["utype"] == "LUXURY STUDIO" else "")
            rows_.append(f'<tr><th>{CFG["channels"][b["channel"]]["label"]} {html.escape(ref)}</th><td>{ty}</td>'
                         f'<td>{len(bs)}</td><td>{ar_date(b["arr"])} – {ar_date(b["dep"])}{" · نزيل حالي" if b["cmh"] else ""}</td><td>${money(b["net"])}</td></tr>')
        un = sum(b["m_nights"] for b in ua)
        cl = ""
        if ctx["clashes"]:
            seen = collections.OrderedDict()
            for b, d in ctx["clashes"]:
                seen.setdefault((b["unit"], CFG["channels"][b["channel"]]["label"], b["ref"]), []).append(d)
            cl = "<p><b class=\"warn\">تعارض:</b> " + " · ".join(
                f'{u} {lab} ليلة {" و".join(str(d.day) for d in ds)} {MONTHS_AR[ds[0].month - 1]}'
                for (u, lab, r), ds in seen.items()) + "</p>"
        tbl = (f'<div class="tblwrap"><table class="sum"><thead><tr><th>الحجز</th><th>النوع</th><th>غرف</th>'
               f'<th>المدة</th><th>صافي الليلة</th></tr></thead><tbody>{"".join(rows_)}</tbody></table></div>') if rows_ else ""
        cmnote = (f'<div class="cmbox"><h4>حجوزات من غير رقم وحدة · {un} ليلة (محسوبة في الإجمالي)</h4>{tbl}{cl}</div>')
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    return (tpl.replace("/*FONTS*/", font_face())
            .replace("{{PERIOD}}", period).replace("{{WEEK}}", wk_txt).replace("{{ASOF}}", ar_date(asof, True))
            .replace("{{LABEL}}", label).replace("{{CMNOTE}}", cmnote).replace("{{SUMMARY}}", "".join(trs)).replace("{{MARKUP}}", "".join(mrows))
            .replace("{{MKHEAD}}", "".join(f'<th>{CFG["channels"][k]["label"]}</th>' for k in CFG["markup_channels"]))
            .replace("{{MIX}}", mix or "—").replace("{{RULES}}", rules)
            .replace("{{FILES}}", " · ".join(html.escape(x) for x in ctx["used"]))
            .replace("{{PAGES}}", "".join(pages)))


def to_pdf(html_path, pdf_path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.emulate_media(color_scheme="light")
        pg.goto(html_path.as_uri())
        pg.wait_for_timeout(300)
        pg.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=True)
        b.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exports", nargs="+")
    ap.add_argument("--asof")
    ap.add_argument("--week")
    ap.add_argument("--label", default="")
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args()
    ctx = build(a)
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    name = f"DHB Weekly Calendar {ctx['week'][0].isoformat()}"
    hp = out / f"{name}.html"
    hp.write_text(render(ctx), encoding="utf-8")
    print("html", hp)
    if not a.no_pdf:
        to_pdf(hp, out / f"{name}.pdf")
        print("pdf ", out / f"{name}.pdf")
    G = collections.Counter()
    for x in ctx["totals"].values():
        G.update(x)
    print(f"units {G['units']} nights {G['nights']} sold {G['sold']} past-unsold {G['past']} free {G['free']} check-ins {G['ci']}")
    print(f"CM-only nights in month {ctx['cm_nights']} | CM rooms with no unit {len(ctx['unassigned'])} | clashes {len(ctx['clashes'])}")
