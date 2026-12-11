# DHB Stays - upcoming bookings review (price, net, platform) + channel-manager cross-check
# Usage: python -I -X utf8 review_bookings.py <Kwentra individual-reservations-export.xlsx> <reservations_summary_report.csv> [--asof YYYY-MM-DD]
# Output: out/مراجعة الحجوزات القادمة <asof>.xlsx  (no guest names)
import collections, csv, datetime as dt, re, statistics, sys, pathlib
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import FormulaRule
from openpyxl.comments import Comment
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_weekly as W

HERE = W.HERE
FLOOR = {"STUDIO": 40, "LUXURY STUDIO": 65, "1BR": 55, "2BR": 80}
NEW_RATES = dt.date(2026, 11, 24)
F = "Arial"
HDR = PatternFill("solid", fgColor="2E2A27")
YEL = PatternFill("solid", fgColor="FFF2CC")
RED = PatternFill("solid", fgColor="F8D0CE")
AMB = PatternFill("solid", fgColor="FCE8C8")
GRN = PatternFill("solid", fgColor="D4EDDA")
thin = Border(bottom=Side(style="thin", color="DDD6CE"))


def unit_from_room(room, room_type=""):
    return W.code_of(room_type) or W.room_no(room) or W.code_of(room)


def load_kwentra(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rs = list(ws.iter_rows(values_only=True))
    h = rs[0]
    return [dict(zip(h, r)) for r in rs[1:] if r[0]]


def load_sm(path):
    rows = collections.defaultdict(list)
    for x in csv.DictReader(open(path, encoding="utf-8-sig")):
        rows[x["Channel reference"].strip()].append(x)
    return {k: v[-1] for k, v in rows.items()}


def head(ws, cols, widths):
    for i, (c, w) in enumerate(zip(cols, widths), 1):
        cell = ws.cell(1, i, c)
        cell.font = Font(name=F, bold=True, color="FFFFFF")
        cell.fill = HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    ws.row_dimensions[1].height = 34
    ws.freeze_panes = "A2"
    ws.sheet_view.rightToLeft = True


def main(kw_path, sm_path, asof):
    units = W.load_units()
    T = {u["code"]: u["type"] for u in units}
    tu = collections.defaultdict(list)
    for u in units:
        tu[u["type"]].append(u["code"])
    R = W.Rates()
    K_all = load_kwentra(kw_path)
    live = [x for x in K_all if not str(x.get("State", "")).lower().startswith(("cancel", "no show"))]  # all real stays
    K = [x for x in live if x.get("State", "Expected") in ("Expected", "Checked In") and x["Departure"].date() > asof]
    SM = load_sm(sm_path)

    wb = openpyxl.Workbook()
    # ---- settings
    st = wb.active
    st.title = "الإعدادات"
    st.sheet_view.rightToLeft = True
    st["A1"] = "الإعدادات — الخلايا الصفرا بتتعدّل والملف كله بيتحسب من جديد"
    st["A1"].font = Font(name=F, bold=True, size=12)
    st.append([])
    st.append(["المنصة (كود)", "الاسم", "معامل الصافي", "متأكد؟", "القاعدة"])
    chans = list(W.CFG["channels"].items())
    for k, c in chans:
        st.append([k, c["label"], c["net_factor"], "نعم" if c["verified"] else "لسه", c["rule"]])
    r0 = 4
    r1 = r0 + len(chans) - 1
    st.append([])
    st.append(["النوع", "أقل صافي لليلة $", "", "", "المصدر"])
    f0 = st.max_row + 1
    for t, v in FLOOR.items():
        st.append([t, v, "", "", "حدود المالك 24/11/2026 (شاتات Airbnb وTrip)"])
    f1 = st.max_row
    for row in st.iter_rows(min_row=3, max_row=f1):
        for c in row:
            c.font = Font(name=F, bold=c.row in (3, f0 - 1))
    for r in list(range(r0, r1 + 1)):
        st.cell(r, 3).fill = YEL
        st.cell(r, 3).font = Font(name=F, color="0000FF")
    for r in range(f0, f1 + 1):
        st.cell(r, 2).fill = YEL
        st.cell(r, 2).font = Font(name=F, color="0000FF")
    for col, w in zip("ABCDE", (16, 16, 13, 9, 95)):
        st.column_dimensions[col].width = w
    ch_rng = f"الإعدادات!$A${r0}:$A${r1}"
    fac_rng = f"الإعدادات!$C${r0}:$C${r1}"
    ty_rng = f"الإعدادات!$A${f0}:$A${f1}"
    fl_rng = f"الإعدادات!$B${f0}:$B${f1}"

    # ---- bookings
    ws = wb.create_sheet("الحجوزات القادمة")
    cols = ["رقم Kwentra", "رقم المنصة", "المنصة", "الوحدة", "النوع", "الوصول", "المغادرة", "الليالي", "تاريخ الحجز",
            "اتحجز", "سعر Kwentra لليلة $", "معامل الصافي", "صافي الليلة $", "المستهدف لليلة $", "أقل صافي $",
            "الفرق عن المستهدف $", "إجمالي الصافي $", "الحالة", "ملاحظة"]
    head(ws, cols, (11, 20, 10, 9, 14, 11, 11, 7, 11, 12, 11, 9, 10, 11, 9, 11, 11, 16, 40))
    ws.cell(1, 14).comment = Comment("متوسط الصافي المستهدف لليالي الحجز: ملف Base لحد 30/11، وبعد كده بيتحرك بنفس نسبة سعر Booking؛ اللاكشري = الاستوديو × 1.625. رقم ثابت محسوب من build_weekly.py.", "Claude")
    kw_refs = {}
    rows = []
    for x in K:
        code = unit_from_room(x["Room"], x.get("Room Type"))
        ch = W.channel_key(x["Channel"])
        arr, dep = x["Arrival"].date(), x["Departure"].date()
        nights = [arr + dt.timedelta(i) for i in range((dep - arr).days)]
        tg = [t for t in (R.target(code, T.get(code, "STUDIO"), n, tu) for n in nights) if t]
        ref = str(x["Voucher no"] or "").split("_")[0].strip()
        note = []
        if x.get("State") == "Checked In":
            note.append("نزيل حالي")
        s = SM.get(ref)
        if s and s["Booking status"] == "Cancelled":
            note.append(f"ملغي في الـ Channel Manager يوم {s['Cancelled-on date'][:10]} ولسه {x.get('State', 'Expected')} في Kwentra")
        rate = x["Rate amount"]
        if rate and rate > W.CFG["egp_threshold"]:
            note.append(f"السعر في Kwentra {rate:,.0f} جنيه ÷ {W.CFG['egp_per_usd']}")
            rate = round(rate / W.CFG["egp_per_usd"], 2)
        note = " · ".join(note)
        rows.append([int(x["ID"]), ref or x["Confirmation no"], W.CFG["channels"][ch]["label"], code, T.get(code, "؟"), arr, dep,
                     len(nights), x["Created on"].date(), "قبل الأسعار الجديدة" if x["Created on"].date() < NEW_RATES else "بعد 24/11",
                     rate, ch, round(statistics.mean(tg), 1) if tg else None, note])
    kw_refs = {str(x["Voucher no"] or "").split("_")[0].strip(): 1 for x in live}
    kw_refs.pop("", None)
    kw_stays = {(unit_from_room(x["Room"], x.get("Room Type")), x["Arrival"].date()) for x in live}
    # channel-manager bookings missing from Kwentra (owner 2 Dec: merge them with all the sold bookings)
    cm_occ = collections.defaultdict(dict)
    for x in live:
        a, d = x["Arrival"].date(), x["Departure"].date()
        while a < d:
            cm_occ[unit_from_room(x["Room"], x.get("Room Type"))][a] = f'{x["Channel"]} من {x["Arrival"].date()}'
            a += dt.timedelta(1)
    n_cm = 0
    cm_future = set()
    for b in W.cm_rooms(sm_path, set(kw_refs), T, kw_stays):
        if b["arr"] < asof:
            continue
        cm_future.add(b["ref"])
        n_cm += 1
        nights = [b["arr"] + dt.timedelta(i) for i in range((b["dep"] - b["arr"]).days)]
        ut = T.get(b["unit"]) if b["unit"] else b["utype"]
        tg = [t for t in ((R.target(b["unit"], ut, n, tu) if b["unit"] in T else W.type_target(R, ut, n, tu)) for n in nights) if t]
        bk = dt.date.fromisoformat(b["booked"])
        note = ["مش موجود في Kwentra: لازم يتدخل يدوي"]
        if b["delivery"] == "Failed":
            note.append("التوصيل Failed")
        if b["rooms"] > 1:
            note.append(f"حجز واحد فيه {b['rooms']} غرف بإجمالي واحد، السعر متقسم حسب النوع")
        if not b["unit"]:
            note.append(f"مفيش رقم وحدة: «{b['room_name']}»" + (" (النوع مرجّح لاكشري)" if ut == "LUXURY STUDIO" else ""))
        clash = sorted({cm_occ[b["unit"]][n] for n in nights if b["unit"] and n in cm_occ[b["unit"]]})
        if clash:
            note.append("متداخل مع " + " · ".join(clash))
        rows.append(["CM فقط", b["ref"], W.CFG["channels"][b["channel"]]["label"], b["unit"] or "مش واضح", ut or "STUDIO", b["arr"], b["dep"],
                     len(nights), bk, "قبل الأسعار الجديدة" if bk < NEW_RATES else "بعد 24/11", b["rate"], b["channel"],
                     round(statistics.mean(tg), 1) if tg else None, " · ".join(note)])
    rows.sort(key=lambda r: (r[5], r[3]))
    for i, r in enumerate(rows, 2):
        ch = r[11]
        vals = r[:11]
        for j, v in enumerate(vals, 1):
            ws.cell(i, j, v)
        ws.cell(i, 12, f'=INDEX({fac_rng},MATCH("{ch}",{ch_rng},0))')
        ws.cell(i, 13, f"=ROUND(K{i}*L{i},1)")
        ws.cell(i, 14, r[12])
        ws.cell(i, 15, f"=INDEX({fl_rng},MATCH(E{i},{ty_rng},0))")
        ws.cell(i, 16, f'=IF(N{i}="","",M{i}-N{i})')
        ws.cell(i, 17, f"=M{i}*H{i}")
        ws.cell(i, 18, f'=IF(M{i}<O{i},"تحت الحد الأدنى",IF(AND(N{i}<>"",M{i}<N{i}),"تحت المستهدف","تمام"))')
        ws.cell(i, 19, r[13])
        for j in range(1, 20):
            c = ws.cell(i, j)
            c.font = Font(name=F, color="0000FF" if j in (11, 14) else "000000")
            c.border = thin
        for j in (6, 7, 9):
            ws.cell(i, j).number_format = "yyyy-mm-dd"
        for j in (11, 13, 14, 15, 16, 17):
            ws.cell(i, j).number_format = "#,##0.0;(#,##0.0);-"
        ws.cell(i, 12).number_format = "0.0000"
    n = len(rows) + 1
    ws.auto_filter.ref = f"A1:S{n}"
    ws.conditional_formatting.add(f"R2:R{n}", FormulaRule(formula=[f'$R2="تحت الحد الأدنى"'], fill=RED))
    ws.conditional_formatting.add(f"R2:R{n}", FormulaRule(formula=[f'$R2="تحت المستهدف"'], fill=AMB))
    ws.conditional_formatting.add(f"R2:R{n}", FormulaRule(formula=[f'$R2="تمام"'], fill=GRN))
    ws.conditional_formatting.add(f"S2:S{n}", FormulaRule(formula=[f'ISNUMBER(SEARCH("ملغي",$S2))'], fill=RED))
    ws.conditional_formatting.add(f"S2:S{n}", FormulaRule(formula=[f'$S2<>""'], fill=AMB))
    ws.cell(1, 1).comment = Comment("«CM فقط» = حجز شغال في الـ Channel Manager ومش موجود في Kwentra. سعره = إجمالي الـ CM ÷ الليالي (÷ الغرف حسب النوع لو أكتر من غرفة)، ومتحسب مع باقي الحجوزات.", "Claude")
    B = f"'الحجوزات القادمة'!"

    # ---- missing in Kwentra
    ms = wb.create_sheet("ناقصة في Kwentra")
    head(ms, ["المنصة", "رقم المنصة", "الوحدة (من اسم الغرفة)", "اسم الغرفة على المنصة", "الوصول", "المغادرة", "الليالي",
              "إجمالي السعر $", "سعر الليلة $", "الحالة في الـ CM", "التوصيل لـ Kwentra", "تاريخ الحجز", "متداخل مع حجز في Kwentra؟", "ملاحظة"],
         (12, 20, 12, 46, 11, 11, 7, 11, 10, 10, 12, 11, 34, 38))
    occ = collections.defaultdict(dict)
    for x in live:
        code = unit_from_room(x["Room"], x.get("Room Type"))
        a, d = x["Arrival"].date(), x["Departure"].date()
        while a < d:
            occ[code][a] = f'{x["Channel"]} {x["Arrival"].date()}'
            a += dt.timedelta(1)
    miss = [s for ref, s in SM.items() if ref in cm_future]
    miss.sort(key=lambda s: s["Check-in"])
    for i, s in enumerate(miss, 2):
        m = re.search(r"([BG])\s?-?(\d{3})", s["Room"])
        code = f"{m[1]}-{m[2]}" if m else ""
        a, d = dt.date.fromisoformat(s["Check-in"]), dt.date.fromisoformat(s["Check-out"])
        clash = sorted({occ[code][x] for x in (a + dt.timedelta(k) for k in range((d - a).days)) if code and x in occ[code]})
        tot = float(re.sub(r"[^\d.]", "", s["Total price"]) or 0)
        vals = [s["Channel"], s["Channel reference"], code or "مش واضح", s["Room"], a, d, (d - a).days, tot, None,
                s["Booking status"], s["Connectivity delivery"] or "—", s["Booked-on date"][:10], " · ".join(clash) or "لا",
                "وصول النهارده: ممكن يكون عمل شيك إن (التصدير فيه Expected بس)" if a == asof else ""]
        for j, v in enumerate(vals, 1):
            ms.cell(i, j, v).font = Font(name=F)
            ms.cell(i, j).border = thin
        ms.cell(i, 9, f"=IF(G{i}>0,H{i}/G{i},0)")
        for j in (5, 6):
            ms.cell(i, j).number_format = "yyyy-mm-dd"
        for j in (8, 9):
            ms.cell(i, j).number_format = "#,##0.00"
    mn = len(miss) + 1
    ms.auto_filter.ref = f"A1:N{mn}"
    ms.conditional_formatting.add(f"M2:M{mn}", FormulaRule(formula=['$M2<>"لا"'], fill=RED))
    ms.conditional_formatting.add(f"K2:K{mn}", FormulaRule(formula=['$K2="Failed"'], fill=AMB))

    # ---- summary
    sm = wb.create_sheet("ملخص", 0)
    sm.sheet_view.rightToLeft = True
    sm["A1"] = f"مراجعة الحجوزات القادمة — من {asof.isoformat()} (تصدير Kwentra + تقرير الـ Channel Manager)"
    sm["A1"].font = Font(name=F, bold=True, size=13)
    sm.append([])
    sm.append(["المنصة", "حجوزات", "ليالي", "إجمالي الصافي $", "متوسط صافي الليلة $", "حجوزات تحت الحد الأدنى", "حجوزات تحت المستهدف أو الحد", "منها اتحجز قبل 24/11"])
    hr = sm.max_row
    labels = [c["label"] for _, c in chans]
    for lab in labels:
        r = sm.max_row + 1
        sm.append([lab, f'=COUNTIF({B}$C:$C,A{r})', f'=SUMIF({B}$C:$C,A{r},{B}$H:$H)', f'=SUMIF({B}$C:$C,A{r},{B}$Q:$Q)',
                   f'=IF(C{r}>0,D{r}/C{r},0)', f'=COUNTIFS({B}$C:$C,A{r},{B}$R:$R,"تحت الحد الأدنى")',
                   f'=B{r}-COUNTIFS({B}$C:$C,A{r},{B}$R:$R,"تمام")', f'=COUNTIFS({B}$C:$C,A{r},{B}$J:$J,"قبل الأسعار الجديدة")'])
    lr = sm.max_row
    r = lr + 1
    sm.append(["الإجمالي", f"=SUM(B{hr+1}:B{lr})", f"=SUM(C{hr+1}:C{lr})", f"=SUM(D{hr+1}:D{lr})", f"=IF(C{r}>0,D{r}/C{r},0)",
               f"=SUM(F{hr+1}:F{lr})", f"=SUM(G{hr+1}:G{lr})", f"=SUM(H{hr+1}:H{lr})"])
    sm.append([])
    sm.append(["النوع", "حجوزات", "ليالي", "إجمالي الصافي $", "متوسط صافي الليلة $", "أقل صافي $", "حجوزات تحت الحد الأدنى"])
    h2 = sm.max_row
    for t in W.CFG["type_order"]:
        r = sm.max_row + 1
        sm.append([t, f'=COUNTIF({B}$E:$E,A{r})', f'=SUMIF({B}$E:$E,A{r},{B}$H:$H)', f'=SUMIF({B}$E:$E,A{r},{B}$Q:$Q)',
                   f'=IF(C{r}>0,D{r}/C{r},0)', f"=INDEX({fl_rng},MATCH(A{r},{ty_rng},0))", f'=COUNTIFS({B}$E:$E,A{r},{B}$R:$R,"تحت الحد الأدنى")'])
    l2 = sm.max_row
    sm.append([])
    sm.append(["قبل/بعد الأسعار الجديدة (24/11)", "حجوزات", "ليالي", "إجمالي الصافي $", "متوسط صافي الليلة $", "", "حجوزات تحت الحد الأدنى"])
    h3 = sm.max_row
    for lab in ("قبل الأسعار الجديدة", "بعد 24/11"):
        r = sm.max_row + 1
        sm.append([lab, f'=COUNTIF({B}$J:$J,A{r})', f'=SUMIF({B}$J:$J,A{r},{B}$H:$H)', f'=SUMIF({B}$J:$J,A{r},{B}$Q:$Q)',
                   f'=IF(C{r}>0,D{r}/C{r},0)', "", f'=COUNTIFS({B}$J:$J,A{r},{B}$R:$R,"تحت الحد الأدنى")'])
    l3 = sm.max_row
    sm.append([])
    M = "'ناقصة في Kwentra'!"
    sm.append(["تنبيهات"])
    ha = sm.max_row
    sm.append(["حجوزات شغالة في الـ Channel Manager ومش موجودة في Kwentra", f'=COUNTA({M}$B:$B)-1'])
    sm.append(["  اتضافوا لشيت الحجوزات القادمة كـ «CM فقط» (غرفة لكل سطر)", f'=COUNTIF({B}$A:$A,"CM فقط")'])
    sm.append(["منها متداخلة مع حجز تاني في Kwentra (خطر أوفر بوكينج)", f'=COUNTIFS({M}$M:$M,"<>لا",{M}$B:$B,"<>")-1'])
    sm.append(["منها التوصيل لـ Kwentra Failed", f'=COUNTIF({M}$K:$K,"Failed")'])
    sm.append(["حجوزات ملغية في الـ Channel Manager ولسه شغالة في Kwentra", f'=COUNTIF({B}$S:$S,"*ملغي في الـ Channel*")'])
    sm.append([])
    sm.append(["ملاحظة: الصافي = سعر Kwentra × معامل المنصة من شيت الإعدادات. Agoda وExpedia وAirbnb لسه هيتأكدوا من تحويلات فعلية. مفيش أسماء ضيوف في الملف."])
    for row in sm.iter_rows(min_row=3, max_row=sm.max_row):
        for c in row:
            c.font = Font(name=F, bold=c.row in (hr, h2, h3, ha, lr + 1))
            if c.row in (hr, h2, h3):
                c.font = Font(name=F, bold=True, color="FFFFFF")
                c.fill = HDR
                c.alignment = Alignment(wrap_text=True, horizontal="center")
            if c.column in (4, 5) and c.row not in (hr, h2, h3):
                c.number_format = "#,##0.0;(#,##0.0);-"
    for col, w in zip("ABCDEFGH", (52, 10, 10, 15, 14, 14, 16, 14)):
        sm.column_dimensions[col].width = w
    sm.cell(ha, 1).fill = RED
    out = HERE / "out" / f"مراجعة الحجوزات القادمة {asof.isoformat()}.xlsx"
    wb.save(out)
    print(out, "| bookings", len(rows), "(of which CM-only rooms", n_cm, ") | missing in Kwentra", len(miss))
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    asof = dt.date.today()
    if "--asof" in sys.argv:
        asof = dt.date.fromisoformat(sys.argv[sys.argv.index("--asof") + 1])
        a = [x for x in a if x != asof.isoformat()]
    main(a[0], a[1], asof)
