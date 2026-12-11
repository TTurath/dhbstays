# Build Trip.com 6-month pricing model + upload CSVs (Trip.com chat, 2026-11-24, v2 after owner's payout screens)
# Run from the DHB STAYS folder:  python -I "Channels/Trip.com/_tools/build_trip_6m.py" [design_discount]
#   design_discount = additive discount the base price is designed on (default 0.30 = deepest live stack: regular 10% + XPOS 10% + TripPlus 10%)
#
# Trip.com mechanics confirmed from 3 payout screens (24/11/2026):
#   * the loaded rate is the "Original room rate (incl. taxes and fees)" -> VAT 14% + city 1% are INSIDE the price
#   * promotion discounts are ADDITIVE on the original rate (10% + 10% + 10% = 30%, not 27.1%)
#   * Commission 15% of the final (discounted, tax-inclusive) rate
#   * Supplementary Commission for PPP 3% of the final rate
#   * CoinPlus point distribution = 5% x original rate x (1 - 15%)
#   * payout = final - commission - PPP - CoinPlus ; payout still contains the taxes the property must pay
import csv, glob, math, os, sys
from datetime import date, timedelta
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as L

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "Channels", "Trip.com")
XLSX = os.path.join(OUT_DIR, "Trip.com Pricing 6M 24Nov26-31May27.xlsx")
CSV_MAIN = os.path.join(OUT_DIR, "rate proposal - Trip 24Nov26-31May27.csv")
CSV_NEW = os.path.join(OUT_DIR, "rate proposal - Trip 24Nov26-31May27 (new units - after mapping).csv")
START, END = date(2026, 11, 24), date(2027, 5, 31)

A = dict(Tax=0.15, Comm=0.15, PPP=0.03, Coin=0.05, CoinOn=1,
         Targ=0.10, TP=0.10, Reg=0.10, Late=0.20, Pkg=0.15, Camp=0.15, LTD=0.30,
         PromoA=0.10, PromoB=0.15, PromoC=0.20, EGP=53.8)
D0 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
FLOORS = [("STUDIO", "استوديو", 40, "S"), ("LUXURY STUDIO", "استوديو لاكشري", 65, "X"),
          ("1BR", "غرفة وصالة", 55, "One"), ("2BR", "غرفتين وصالة", 80, "Two")]
DOW = [("الأحد", 0), ("الاتنين", 0), ("التلات", 0), ("الأربع", 0), ("الخميس", 0.12), ("الجمعة", 0.12), ("السبت", 0)]
SEASONS = [
    (date(2026, 11, 24), "أواخر نوفمبر – هادي", 0, "", (76, 97, 115)),
    (date(2026, 12, 1), "ديسمبر قبل الأعياد", 0, "", (76, 97, 115)),
    (date(2026, 12, 20), "الكريسماس", 0.10, "", (83, 107, 127)),
    (date(2026, 12, 27), "رأس السنة", 0.30, "أقل إقامة 3 ليالي للوصول 29–31/12", (98, 126, 150)),
    (date(2027, 1, 1), "بعد رأس السنة", 0.20, "أقل إقامة ليلتين", (91, 117, 138)),
    (date(2027, 1, 4), "عيد الميلاد القبطي 7/1", 0.15, "", (87, 112, 132)),
    (date(2027, 1, 9), "منتصف يناير", 0, "", (76, 97, 115)),
    (date(2027, 1, 20), "معرض الكتاب + 25 يناير", 0.05, "", (80, 102, 121)),
    (date(2027, 2, 3), "أوائل فبراير", 0, "", (76, 97, 115)),
    (date(2027, 2, 9), "رمضان (تقديري)", 0, "", (76, 97, 115)),
    (date(2027, 3, 10), "عيد الفطر (تقديري)", 0.15, "", (87, 112, 132)),
    (date(2027, 3, 15), "ربيع – موسم عالي", 0.05, "", (80, 102, 121)),
    (date(2027, 5, 1), "عيد العمال + شم النسيم", 0.10, "", (83, 107, 127)),
    (date(2027, 5, 5), "مايو", 0, "", (76, 97, 115)),
    (date(2027, 5, 15), "عيد الأضحى (تقديري)", 0.15, "", (87, 112, 132)),
    (date(2027, 5, 22), "أواخر مايو – هادي", 0, "", (76, 97, 115)),
]

# ---------------- python mirror ----------------
def rup(x):
    return math.ceil(round(x, 9))
K = 1 - A["Tax"] / (1 + A["Tax"]) - A["Comm"] - A["PPP"]
CR = A["CoinOn"] * A["Coin"] * (1 - A["Comm"])
def netf(D):
    return (1 - D) * K - CR
base = {k: rup(f / netf(D0)) for _, _, f, k in FLOORS}
floor = {k: f for _, _, f, k in FLOORS}
def season(d):
    s = SEASONS[0]
    for x in SEASONS:
        if x[0] <= d:
            s = x
    return s
def price(d, k):
    return rup(base[k] * (1 + season(d)[2]) * (1 + DOW[(d.weekday() + 1) % 7][1]))
def tag(p, k):
    for lvl in (A["PromoC"], A["PromoB"], A["PromoA"]):
        if round(p * netf(D0 + lvl), 2) >= floor[k]:
            return lvl
    return 0
days = [START + timedelta(i) for i in range((END - START).days + 1)]

# ---------------- units ----------------
mw = openpyxl.load_workbook(os.path.join(ROOT, "DHB Units Database", "DHB Units Master.xlsx"), data_only=True).worksheets[0]
units = [(r[0], r[1], int(r[4])) for r in mw.iter_rows(min_row=2, values_only=True) if r[0] and r[1]]
NEW_UNITS = {"B-308", "B-507", "B-508", "B-509"}
TYPE_KEY = {"STUDIO": "S", "LUXURY STUDIO": "X", "1BR": "One", "2BR": "Two"}

# ---------------- old Trip rates + recent bookings ----------------
old_rates = {}
with open(os.path.join(ROOT, "Rate Proposal Nov-Dec 2026", "rate update - Trip Nov26-Jan27.csv"), encoding="utf-8-sig") as fh:
    for row in csv.DictReader(fh):
        old_rates.setdefault(row["Room Type"].strip(), []).append(
            (date.fromisoformat(row["From Date"]), date.fromisoformat(row["To Date"]), float(row["1 Adult"])))
def old_bar(label, d):
    for f, t, v in old_rates.get(label, []):
        if f <= d <= t:
            return v
    return None
bookings = []
for p in sorted(glob.glob(os.path.join(ROOT, "dhb stays daily sales", "Actual Arrival 2026-11-*.xlsx"))):
    d = date.fromisoformat(os.path.basename(p)[15:25])
    on = False
    for r in openpyxl.load_workbook(p, data_only=True).active.iter_rows(values_only=True):
        s = [x for x in r if x is not None]
        if not s:
            continue
        if len(s) == 1 and isinstance(s[0], str):
            on = "trip" in s[0].lower()
            continue
        if on and len(s) >= 4 and isinstance(s[1], str) and " " in s[1] and isinstance(s[3], (int, float)):
            label = s[1].strip()
            typ, unit = label.rsplit(" ", 1)
            bookings.append((d, unit, typ, s[2], float(s[3]), old_bar(label, d)))

# ---------------- styles ----------------
NAVY = "1F3864"
F_HEAD = PatternFill("solid", fgColor=NAVY)
F_SUB = PatternFill("solid", fgColor="D9E1F2")
F_IN = PatternFill("solid", fgColor="FFF2CC")
F_NOTE = PatternFill("solid", fgColor="F2F2F2")
F_TRIP = PatternFill("solid", fgColor="E2EFDA")
F_RED = PatternFill("solid", fgColor="F8CBAD")
F_OK = PatternFill("solid", fgColor="C6EFCE")
WHITE_B = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)
BLUE = Font(color="0000FF")
TITLE = Font(bold=True, size=14, color=NAVY)
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
WRAP = Alignment(wrap_text=True, vertical="top")
USD, USD0, PCT, TAGF = '"$"#,##0.00', '"$"#,##0', '0.0%', '0%;;"—"'

wb = openpyxl.Workbook()
def sheet(nm, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = nm
    ws.sheet_view.rightToLeft = True
    return ws
def name(n, ref):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)
def header(ws, row, labels, col=1, fill=F_HEAD, font=WHITE_B):
    for i, l in enumerate(labels):
        c = ws.cell(row, col + i, l)
        c.fill, c.font, c.alignment, c.border = fill, font, CENTER, BOX
def widths(ws, w):
    for k, v in w.items():
        ws.column_dimensions[k].width = v
def boxrow(ws, r, n):
    for cc in range(1, n + 1):
        ws.cell(r, cc).border = BOX
NET = "({P}*((1-({D}))*Keep-CoinRate))"   # net after Trip deductions and after paying the taxes inside the price

# ================= اقرأني =================
ws = sheet("اقرأني", True)
lines = [
    ("تسعير Trip.com – 6 شهور يوم بيوم (24/11/2026 → 31/5/2027)", TITLE),
    ("الهدف (المالك 24/11): الصافي ما يقلش عن: استوديو 40$ · استوديو لاكشري 65$ · غرفة وصالة 55$ · غرفتين وصالة 80$ – بعد كل خصومات Trip وبعد ما تدفع الضرايب.", None),
    ("إزاي Trip.com بيحسب (من 3 شاشات مدفوعات المالك 24/11 – الموديل بيطلّع نفس الـ payout بفرق سنتات):", BOLD),
    ("  • السعر اللي بنرفعه = Original room rate شامل الضرايب (VAT 14% + مدينة 1% جوه السعر، مش فوقه).", None),
    ("  • الخصومات بتتجمع جمع على السعر الأصلي: XPOS 10% + Last Minute 10% + Diamond 10% = 30% (مش 27.1%).", None),
    ("  • عمولة 15% + عمولة إضافية PPP 3% على السعر النهائي، وCoinPlus = 5% × السعر الأصلي × 85%.", None),
    ("  • الـ payout اللي Trip بيحوّله لسه جواه الضرايب ⇒ صافيك = الـ payout − الضرايب.", None),
    ("السعر الأساسي متصمم على أعمق تجميعة شغالة دلوقتي = 30% (Last Minute أو Min Stay + XPOS + TripPlus، أو Late Escape 20% + TripPlus) ⇒ كل العروض الحالية تفضل شغالة وأي حجز صافيه ≥ الحد.", None),
    ("السعر اليومي = السعر الأساسي × (1 + زيادة الموسم) × (1 + زيادة اليوم). ليلة الخميس والجمعة +12%. المواسم نفس مواسم Booking وAirbnb.", None),
    ("الضيف العادي = Mobile/XPOS + TripPlus (20%). التاج = أكبر خصم إضافي (10% / 15% / 20%) ينفع فوق الـ 30% في اليوم ده (مثلاً حملة أعمق أو Limited-time 40%). '—' = ممنوع.", None),
    ("", None),
    ("الشيتات:", BOLD),
    ("الافتراضات – العمولات والبرامج والعروض والحد الأدنى (أصفر) + جدول الاختيارات (20% / 25% / 30%).", None),
    ("المواسم – زيادة كل موسم + مقارنة بـ Booking وبأسعار Trip المحمّلة دلوقتي.", None),
    ("التقويم اليومي – كل يوم: السعر، اللي الضيف العادي بيدفعه، صافيك، والتاج.", None),
    ("أيام العروض – كام يوم ينفع فيه عرض إضافي لكل نوع ولكل شهر.", None),
    ("فحص الخصومات – كل تجميعة على Trip في أرخص يوم: الضيف بيدفع، العمولة، PPP، CoinPlus، الـ payout، الضرايب، صافيك.", None),
    ("مثال الصافي – حجز واحد بنفس شكل شاشة Payment information في eBooking.", None),
    ("تحقق من الشاشات – الـ 3 حجوزات اللي المالك بعتها: الموديل vs الـ payout الحقيقي.", None),
    ("حجوزات Trip الأخيرة – الـ payout في الـ PMS لحجوزات 8–22 نوفمبر vs الحد الأدنى الجديد.", None),
    ("الوحدات – الـ 37 وحدة. 'تتسعّر؟' = 0 يشيلها من ملف الرفع الأساسي.", None),
    ("Upload – ملف الرفع (متولّد بالسكريبت _tools/build_trip_6m.py – لو غيّرت الخصم الدائم أو الحد الأدنى اطلب إعادة التوليد).", None),
    ("", None),
    ("رفع الأسعار بيعمله شات التسعير الشهري. الألوان: أصفر = مدخل · أزرق = رقم مكتوب · أسود = معادلة · أحمر = تحت الحد.", None),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws.cell(i, 1, t)
    c.alignment = WRAP
    if f:
        c.font = f
ws.column_dimensions["A"].width = 135

# ================= الافتراضات =================
ws = sheet("الافتراضات")
ws["A1"] = "افتراضات تسعير Trip.com"; ws["A1"].font = TITLE
ws["A2"] = "الخانات الصفرا = قيم تقدر تغيّرها. الأسود = معادلة. كله مأخوذ من شاشات Trip اللي المالك بعتها 24/11."
header(ws, 4, ["البند", "القيمة", "", "", "ملاحظة"])
rows = [
    (5, "ضرايب جوه السعر (VAT 14% + مدينة 1%)", A["Tax"], "Tax", PCT, "مؤكد: السعر على Trip شامل الضرايب."),
    (6, "عمولة Trip.com (من السعر النهائي)", A["Comm"], "Comm", PCT, "مؤكد من الشاشات."),
    (7, "عمولة إضافية PPP (Preferred Partner)", A["PPP"], "PPP", PCT, "مؤكد 3% من السعر النهائي."),
    (8, "CoinPlus (من السعر الأصلي × (1 − العمولة))", A["Coin"], "Coin", PCT, "مؤكد 5%."),
    (9, "CoinPlus بيتحسب على كل حجز؟ (1/0)", A["CoinOn"], "CoinOn", "0", "حجز 26/12 ما اتحسبش عليه – 1 أأمن."),
    (10, "من كل 1$ من السعر النهائي بيفضلك (قبل CoinPlus)", "=1-Tax/(1+Tax)-Comm-PPP", "Keep", "0.0000", "بعد الضرايب والعمولة وPPP."),
    (11, "CoinPlus كنسبة من السعر الأصلي", "=CoinOn*Coin*(1-Comm)", "CoinRate", "0.00%", ""),
    (13, "Mobile Rate / XPOS (استهداف – واحد بس)", A["Targ"], "Targ", PCT, "فعّال 10%."),
    (14, "TripPlus (Diamond … كل المستويات)", A["TP"], "TP", PCT, "فعّال 10%."),
    (15, "عرض عادي (Last Minute / Minimum Stay)", A["Reg"], "Reg", PCT, "فعّال 10% – واحد بس + استهداف + TripPlus."),
    (16, "Late Escape Deal (موسمي)", A["Late"], "Late", PCT, "فعّال 20% – + TripPlus + CoinPlus بس. الإقامة لحد 7/1."),
    (17, "Package", A["Pkg"], "Pkg", PCT, "فعّال 15% – + TripPlus + CoinPlus بس."),
    (18, "حملة (Black Friday Pre-heat …)", A["Camp"], "Camp", PCT, "فعّال 15% – + CoinPlus بس. الحجز لحد 26/11، الإقامة لحد 31/1."),
    (19, "Limited-time Deal (مش فعّال)", A["LTD"], "LTD", PCT, "+ CoinPlus بس."),
    (21, "الخصم اللي السعر الأساسي متصمم عليه (أسوأ ضيف)", D0, "D0", PCT, "30% = أعمق تجميعة شغالة. لازم يكون ≥ الخانة اللي تحتها."),
    (22, "أعمق تجميعة شغالة دلوقتي على Trip", "=MAX(Targ+Reg+TP,Late+TP,Pkg+TP,Camp,LTD*0)", "LiveWorst", PCT, "عرض عادي + استهداف + TripPlus = 30%."),
    (24, "خصم إضافي – مستوى 1", A["PromoA"], "PromoA", PCT, "يغطي كل العروض الفعّالة (أقصاها 30%)."),
    (25, "خصم إضافي – مستوى 2", A["PromoB"], "PromoB", PCT, ""),
    (26, "خصم إضافي – مستوى 3", A["PromoC"], "PromoC", PCT, ""),
    (28, "سعر الدولار بالجنيه (زي الـ PMS)", A["EGP"], "EGP", "0.00", ""),
    (29, "Booking: Genius 1 + Mobile – للمقارنة", 0.19, "BkDisc", PCT, "Booking بيضيف الضرايب فوق السعر."),
]
for r, label, val, nm, fmt, note in rows:
    ws.cell(r, 1, label).border = BOX
    c = ws.cell(r, 2, val); c.number_format = fmt; c.border = BOX
    if not (isinstance(val, str) and val.startswith("=")):
        c.fill = F_IN
    ws.cell(r, 5, note)
    name(nm, f"'الافتراضات'!$B${r}")
header(ws, 31, ["نوع الوحدة", "أقل صافي $/ليلة", "السعر الأساسي (أرخص يوم، شامل الضرايب)", "صافيك – أسوأ ضيف", "الضيف العادي بيدفع (Mobile/XPOS + TripPlus)"])
for i, (t, ar, f, k) in enumerate(FLOORS):
    r = 32 + i
    ws.cell(r, 1, f"{t} – {ar}")
    c = ws.cell(r, 2, f); c.fill = F_IN; c.number_format = USD0
    c = ws.cell(r, 3, f"=ROUNDUP(B{r}/((1-D0)*Keep-CoinRate),0)"); c.number_format = USD0; c.font = BOLD
    ws.cell(r, 4, "=" + NET.format(P=f"C{r}", D="D0")).number_format = USD
    ws.cell(r, 5, f"=C{r}*(1-Targ-TP)").number_format = USD
    boxrow(ws, r, 5)
    name("Floor" + k, f"'الافتراضات'!$B${r}")
    name("Base" + k, f"'الافتراضات'!$C${r}")
ws.cell(37, 1, "جدول الاختيارات – السعر الأساسي (أرخص يوم، شامل الضرايب) حسب الخصم الدائم").font = BOLD
header(ws, 38, ["الاختيار", "أسوأ ضيف", "استوديو", "لاكشري", "غرفة", "غرفتين", "يعني إيه على Trip"])
opts = [("أ – المقترح: كل العروض الحالية", 0.30, "ما تغيّرش أي عرض. الضيف العادي ≈ سعر Booking، وضيف العروض بيدفع أقل والصافي ≥ الحد."),
        ("Package بدل العروض العادية", 0.25, "اقفل Last Minute وMinimum Stay وLate Escape. سيب Package + الاستهداف + TripPlus."),
        ("ب – استهداف + TripPlus بس", 0.20, "اقفل Last Minute وMinimum Stay وLate Escape وPackage (تتفتح بس في أيام التاج). أرخص للضيف بس أقل من Booking ⇒ Parity.")]
for i, (o, d, note) in enumerate(opts):
    r = 39 + i
    ws.cell(r, 1, o)
    c = ws.cell(r, 2, d); c.number_format = PCT; c.font = BLUE
    for j in range(4):
        c = ws.cell(r, 3 + j, f"=ROUNDUP(B{32+j}/((1-$B{r})*Keep-CoinRate),0)"); c.number_format = USD0
    ws.cell(r, 7, note)
    boxrow(ws, r, 7)
header(ws, 43, ["يوم الأسبوع (ليلة)", "زيادة"])
for i, (d, up) in enumerate(DOW):
    r = 44 + i
    ws.cell(r, 1, d)
    c = ws.cell(r, 2, up); c.fill = F_IN; c.number_format = PCT
    boxrow(ws, r, 2)
name("DowUp", "'الافتراضات'!$B$44:$B$50")
widths(ws, {"A": 48, "B": 14, "C": 22, "D": 18, "E": 18, "F": 12, "G": 70})

# ================= المواسم =================
ws = sheet("المواسم")
ws["A1"] = "المواسم – زيادة كل موسم فوق السعر الأساسي"; ws["A1"].font = TITLE
ws["A2"] = "أسعار وسط الأسبوع (من غير زيادة الخميس/الجمعة). مقارنة اللي الضيف العادي بيدفع شامل الضرايب: Trip بـ Mobile/XPOS + TripPlus vs Booking بـ Genius 1 + Mobile."
header(ws, 4, ["من", "الموسم", "زيادة", "ملاحظة", "Trip استوديو", "Trip لاكشري", "Trip غرفة", "Trip غرفتين",
               "ضيف Trip استوديو", "ضيف Trip غرفة", "ضيف Trip غرفتين",
               "ضيف Booking استوديو", "ضيف Booking غرفة", "ضيف Booking غرفتين",
               "Trip المحمّل دلوقتي استوديو", "Trip المحمّل غرفة", "Trip المحمّل غرفتين"])
for i, (d, nm, up, note, bk) in enumerate(SEASONS):
    r = 5 + i
    ws.cell(r, 1, d).number_format = "dd/mm/yyyy"
    ws.cell(r, 2, nm)
    c = ws.cell(r, 3, up); c.fill = F_IN; c.number_format = PCT
    ws.cell(r, 4, note)
    for j, k in enumerate(["S", "X", "One", "Two"]):
        c = ws.cell(r, 5 + j, f"=ROUNDUP(Base{k}*(1+C{r}),0)"); c.number_format = USD0; c.font = BOLD; c.fill = F_TRIP
    for j, col in enumerate("EGH"):
        ws.cell(r, 9 + j, f"={col}{r}*(1-Targ-TP)").number_format = USD
    for j, v in enumerate(bk):
        ws.cell(r, 12 + j, f"={v}*(1-BkDisc)*(1+Tax)").number_format = USD
    for j, lab in enumerate(["STUDIO G-503", "1BR B-207", "2BR G-104"]):
        v = old_bar(lab, d)
        c = ws.cell(r, 15 + j, v if v is not None else "مفيش سعر"); c.font = BLUE
        if v is not None:
            c.number_format = USD0
    boxrow(ws, r, 17)
last = 4 + len(SEASONS)
name("SeaFrom", f"'المواسم'!$A$5:$A${last}")
name("SeaName", f"'المواسم'!$B$5:$B${last}")
name("SeaUp", f"'المواسم'!$C$5:$C${last}")
ws.cell(last + 2, 1, "Booking = BAR الخيار A (76/97/115 …) × (1 − 19%) × 1.15. Trip المحمّل = rate update - Trip Nov26-Jan27.csv (شامل الضرايب على Trip، ولحد 31/1 بس).")
widths(ws, {"A": 12, "B": 24, "C": 9, "D": 28, **{L(c): 11 for c in range(5, 18)}})
ws.freeze_panes = "C5"

# ================= التقويم اليومي =================
ws = sheet("التقويم اليومي")
ws["A1"] = "التقويم اليومي – سعر Trip.com (شامل الضرايب، قبل الخصومات) وصافيك لكل نوع"; ws["A1"].font = TITLE
ws["A2"] = "الضيف العادي = Mobile/XPOS + TripPlus. صافيك = لأسوأ ضيف، بعد العمولة وPPP وCoinPlus والضرايب. التاج = أكبر خصم إضافي مسموح فوق أسوأ ضيف. '—' = ممنوع."
ws.cell(3, 1, "اليوم"); ws.merge_cells("A3:E3")
for t, c0 in [("السعر على Trip.com", 6), ("الضيف العادي بيدفع", 10), ("صافيك – أسوأ ضيف", 14), ("أقصى خصم إضافي (التاج)", 18)]:
    ws.cell(3, c0, t); ws.merge_cells(start_row=3, start_column=c0, end_row=3, end_column=c0 + 3)
ws.cell(3, 22, "كل الوحدات"); ws.cell(3, 23, "السعر بالجنيه"); ws.merge_cells("W3:Z3")
for cc in range(1, 27):
    c = ws.cell(3, cc); c.fill, c.font, c.alignment = F_HEAD, WHITE_B, CENTER
typ = ["استوديو", "لاكشري", "غرفة", "غرفتين"]
header(ws, 4, ["التاريخ", "اليوم", "الموسم", "زيادة الموسم", "زيادة اليوم"] + typ * 4 + ["التاج"] + typ, fill=F_SUB, font=BOLD)
floors_n = ["FloorS", "FloorX", "FloorOne", "FloorTwo"]
bases_n = ["BaseS", "BaseX", "BaseOne", "BaseTwo"]
for i, d in enumerate(days):
    r = 5 + i
    ws.cell(r, 1, d).number_format = "dd/mm/yyyy"
    ws.cell(r, 2, f'=CHOOSE(WEEKDAY(A{r}),"الأحد","الاتنين","التلات","الأربع","الخميس","الجمعة","السبت")')
    ws.cell(r, 3, f"=INDEX(SeaName,MATCH(A{r},SeaFrom,1))")
    ws.cell(r, 4, f"=INDEX(SeaUp,MATCH(A{r},SeaFrom,1))").number_format = PCT
    ws.cell(r, 5, f"=INDEX(DowUp,WEEKDAY(A{r}))").number_format = PCT
    for j in range(4):
        P = f"{L(6 + j)}{r}"
        fl = floors_n[j]
        ws.cell(r, 6 + j, f"=ROUNDUP({bases_n[j]}*(1+D{r})*(1+E{r}),0)").number_format = USD0
        ws.cell(r, 10 + j, f"={P}*(1-Targ-TP)").number_format = USD
        ws.cell(r, 14 + j, "=" + NET.format(P=P, D="D0")).number_format = USD
        ws.cell(r, 18 + j, "=" + "".join(
            f"IF(ROUND({NET.format(P=P, D='D0+' + lv)},2)>={fl},{lv}," for lv in ("PromoC", "PromoB", "PromoA")) + "0)))").number_format = TAGF
        ws.cell(r, 23 + j, f"={P}*EGP").number_format = '#,##0'
    ws.cell(r, 22, f"=MIN(R{r}:U{r})").number_format = TAGF
    boxrow(ws, r, 26)
    if DOW[(d.weekday() + 1) % 7][1] > 0:
        for cc in range(1, 6):
            ws.cell(r, cc).fill = F_NOTE
lr = 4 + len(days)
name("CalDate", f"'التقويم اليومي'!$A$5:$A${lr}")
for j in range(4):
    name(f"CalP{j}", f"'التقويم اليومي'!${L(6+j)}$5:${L(6+j)}${lr}")
    name(f"CalT{j}", f"'التقويم اليومي'!${L(18+j)}$5:${L(18+j)}${lr}")
name("CalTall", f"'التقويم اليومي'!$V$5:$V${lr}")
for col, fl in zip("NOPQ", floors_n):
    ws.conditional_formatting.add(f"{col}5:{col}{lr}", FormulaRule(formula=[f"ROUND({col}5,2)<{fl}"], fill=F_RED))
rng = f"R5:V{lr}"
ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThanOrEqual", formula=["PromoC"], fill=PatternFill("solid", fgColor="63BE7B")))
ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThanOrEqual", formula=["PromoB"], fill=PatternFill("solid", fgColor="A9D08E")))
ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThanOrEqual", formula=["PromoA"], fill=PatternFill("solid", fgColor="E2EFDA")))
widths(ws, {"A": 11, "B": 8, "C": 20, "D": 8, "E": 8, **{L(c): 9 for c in range(6, 27)}})
ws.freeze_panes = "F5"

# ================= أيام العروض =================
ws = sheet("أيام العروض")
ws["A1"] = "أيام العروض – كام يوم ينفع فيه خصم إضافي فوق أسوأ ضيف"; ws["A1"].font = TITLE
ws["A2"] = "مثلاً: Limited-time 40% أو Late Escape 30% في الأيام دي بس. شوف التواريخ بالظبط في 'التقويم اليومي'."
header(ws, 4, ["النوع", "أيام المدة", "إضافي 10%+", "إضافي 15%+", "إضافي 20%", "ممنوع", "أول يوم 10%+", "أقل صافي في المدة", "الحد الأدنى"])
labels = [f"{t} – {ar}" for t, ar, _, _ in FLOORS] + ["كل الوحدات مع بعض (أقل تاج)"]
for i, lab in enumerate(labels):
    r = 5 + i
    T = f"CalT{i}" if i < 4 else "CalTall"
    ws.cell(r, 1, lab)
    ws.cell(r, 2, f"=COUNT({T})")
    for j, pr in enumerate(["PromoA", "PromoB", "PromoC"]):
        ws.cell(r, 3 + j, f'=COUNTIF({T},">="&{pr})')
    ws.cell(r, 6, f"=B{r}-C{r}")
    ws.cell(r, 7, f'=IFERROR(INDEX(CalDate,MATCH(TRUE,INDEX({T}>=PromoA,0),0)),"—")').number_format = "dd/mm/yyyy"
    if i < 4:
        col = "NOPQ"[i]
        ws.cell(r, 8, f"=MIN('التقويم اليومي'!{col}5:{col}{lr})").number_format = USD
        ws.cell(r, 9, f"={floors_n[i]}").number_format = USD0
    boxrow(ws, r, 9)
ws.cell(11, 1, "عدد الأيام في كل شهر اللي ينفع فيها خصم إضافي (كل الوحدات):").font = BOLD
header(ws, 12, ["الشهر", "أيام الشهر في المدة", "10%+", "15%+", "20%"])
months = [("نوفمبر 2026", date(2026, 11, 24), date(2026, 11, 30)), ("ديسمبر 2026", date(2026, 12, 1), date(2026, 12, 31)),
          ("يناير 2027", date(2027, 1, 1), date(2027, 1, 31)), ("فبراير 2027", date(2027, 2, 1), date(2027, 2, 28)),
          ("مارس 2027", date(2027, 3, 1), date(2027, 3, 31)), ("أبريل 2027", date(2027, 4, 1), date(2027, 4, 30)),
          ("مايو 2027", date(2027, 5, 1), date(2027, 5, 31))]
for i, (m, a, b) in enumerate(months):
    r = 13 + i
    rd = f'CalDate,">="&DATE({a.year},{a.month},{a.day}),CalDate,"<="&DATE({b.year},{b.month},{b.day})'
    ws.cell(r, 1, m)
    ws.cell(r, 2, f"=COUNTIFS({rd})")
    for j, pr in enumerate(["PromoA", "PromoB", "PromoC"]):
        ws.cell(r, 3 + j, f'=COUNTIFS({rd},CalTall,">="&{pr})')
    boxrow(ws, r, 5)
widths(ws, {"A": 34, "B": 14, "C": 12, "D": 12, "E": 12, "F": 10, "G": 14, "H": 16, "I": 12})

# ================= فحص الخصومات =================
ws = sheet("فحص الخصومات")
ws["A1"] = "فحص الخصومات – صافيك لليلة في أرخص يوم على Trip.com (الخصومات بتتجمع جمع)"; ws["A1"].font = TITLE
ws["A2"] = "كل العروض الحالية (لحد 30%) آمنة كل يوم. الأحمر = تحت الحد ⇒ ما تتشغّلش غير في أيام التاج."
header(ws, 4, ["النوع", "التجميعة", "إجمالي الخصم", "السعر الأصلي (أرخص يوم)", "الضيف بيدفع (شامل الضرايب)", "عمولة 15%", "PPP 3%",
               "CoinPlus", "الـ payout من Trip", "ضرايب جوه السعر", "صافيك", "الحد الأدنى", "الحكم"])
stacks = [("بدون خصم", "=0"), ("Mobile أو XPOS", "=Targ"), ("Mobile/XPOS + TripPlus (الضيف العادي)", "=Targ+TP"),
          ("Package + TripPlus", "=Pkg+TP"), ("حملة 15%", "=Camp"),
          ("Last Minute / Min Stay + XPOS + TripPlus", "=Reg+Targ+TP"), ("Late Escape 20% + TripPlus", "=Late+TP"),
          ("Limited-time 30%", "=LTD")]
r = 5
for j, (t, ar, f, k) in enumerate(FLOORS):
    for sname, sf in stacks:
        ws.cell(r, 1, f"{t} – {ar}")
        ws.cell(r, 2, sname)
        ws.cell(r, 3, sf).number_format = PCT
        ws.cell(r, 4, f"=MIN(CalP{j})").number_format = USD0
        ws.cell(r, 5, f"=D{r}*(1-C{r})").number_format = USD
        ws.cell(r, 6, f"=E{r}*Comm").number_format = USD
        ws.cell(r, 7, f"=E{r}*PPP").number_format = USD
        ws.cell(r, 8, f"=D{r}*CoinRate").number_format = USD
        ws.cell(r, 9, f"=E{r}-F{r}-G{r}-H{r}").number_format = USD
        ws.cell(r, 10, f"=E{r}*Tax/(1+Tax)").number_format = USD
        ws.cell(r, 11, f"=I{r}-J{r}").number_format = USD
        ws.cell(r, 12, f"=Floor{k}").number_format = USD0
        ws.cell(r, 13, f'=IF(ROUND(K{r},2)>=L{r},"✔ آمن","✘ تحت الحد")')
        boxrow(ws, r, 13)
        if "Late Escape" in sname or "العادي" in sname:
            for cc in range(1, 14):
                ws.cell(r, cc).font = BOLD
        r += 1
ws.conditional_formatting.add(f"M5:M{r-1}", FormulaRule(formula=['LEFT(M5,1)="✘"'], fill=F_RED))
ws.conditional_formatting.add(f"M5:M{r-1}", FormulaRule(formula=['LEFT(M5,1)="✔"'], fill=F_OK))
widths(ws, {"A": 24, "B": 40, "C": 10, "D": 13, "E": 14, "F": 10, "G": 9, "H": 10, "I": 12, "J": 11, "K": 10, "L": 10, "M": 12})
ws.freeze_panes = "C5"

# ================= مثال الصافي =================
ws = sheet("مثال الصافي")
ws["A1"] = "مثال الصافي – حجز واحد على Trip.com (نفس شكل شاشة Payment information)"; ws["A1"].font = TITLE
inp = [(3, "تاريخ الوصول", date(2026, 12, 3), "dd/mm/yyyy"), (4, "عدد الليالي", 3, "0"),
       (5, "Mobile / XPOS؟ (1/0)", 1, "0"), (6, "TripPlus؟ (1/0)", 1, "0"), (7, "عرض عادي % (Last Minute / Min Stay، 0 لو مفيش)", 0, PCT),
       (8, "Late Escape؟ (1/0)", 0, "0"), (9, "Package؟ (1/0)", 0, "0"), (10, "حملة / Limited-time % (0 لو مفيش)", 0, PCT)]
for rr, lab, v, fmt in inp:
    ws.cell(rr, 1, lab)
    c = ws.cell(rr, 2, v); c.fill = F_IN; c.number_format = fmt
ws["C4"] = '="المغادرة "&TEXT(B3+B4,"dd/mm/yyyy")'
ws["A11"] = "إجمالي الخصم (جمع)"
ws["B11"] = "=IF(B10>0,B10,IF(B9=1,Pkg+B6*TP,IF(B8=1,Late+B6*TP,B5*Targ+B7+B6*TP)))"
ws["B11"].number_format = PCT
ws["C11"] = "حملة/Limited-time ⇒ لوحدها · Package أو Late Escape ⇒ + TripPlus · غير كده ⇒ استهداف + عرض عادي + TripPlus"
header(ws, 13, ["البند", "STUDIO\nاستوديو", "LUXURY STUDIO\nلاكشري", "1BR\nغرفة وصالة", "2BR\nغرفتين وصالة", "ملاحظة"])
calc = [
    ("Original room rate (الحجز كله)", "=SUMIFS(CalP{j},CalDate,\">=\"&$B$3,CalDate,\"<\"&$B$3+$B$4)", USD, "شامل الضرايب"),
    ("Discounts", "=-{c}14*$B$11", USD, ""),
    ("Final room rate", "={c}14+{c}15", USD, "اللي الضيف بيدفعه"),
    ("Commission", "=-{c}16*Comm", USD, ""),
    ("Supplementary Commission for PPP", "=-{c}16*PPP", USD, ""),
    ("CoinPlus – point distribution", "=-{c}14*CoinRate", USD, ""),
    ("Your payout", "=SUM({c}16:{c}19)", USD, "اللي Trip بيحوّله"),
    ("الضرايب اللي جوه (City Tax + VAT)", "=-{c}16*Tax/(1+Tax)", USD, "بتدفعها انت"),
    ("صافيك للحجز كله", "={c}20+{c}21", USD, ""),
    ("صافيك لليلة", "={c}22/$B$4", USD, ""),
    ("الحد الأدنى لليلة", "={fl}", USD0, ""),
    ("الحكم", '=IF(ROUND({c}23,2)>={c}24,"✔ آمن","✘ تحت الحد")', None, ""),
    ("أقل تاج في الليالي دي", "=_xlfn.MINIFS(CalT{j},CalDate,\">=\"&$B$3,CalDate,\"<\"&$B$3+$B$4)", TAGF, "أكبر خصم إضافي فوق أسوأ ضيف"),
]
for i, (lab, f, fmt, note) in enumerate(calc):
    rr = 14 + i
    ws.cell(rr, 1, lab).border = BOX
    for j in range(4):
        c = ws.cell(rr, 2 + j, f.format(j=j, c="BCDE"[j], fl=floors_n[j]))
        c.border = BOX
        if fmt:
            c.number_format = fmt
    ws.cell(rr, 6, note)
for rr in (20, 22, 23):
    for cc in range(1, 6):
        ws.cell(rr, cc).font = BOLD
ws["A28"] = "الحجز لازم يكون جوه المدة 24/11/2026 → 31/5/2027."
dv = DataValidation(type="whole", operator="between", formula1="0", formula2="1"); ws.add_data_validation(dv)
for a in ("B5", "B6", "B8", "B9"):
    dv.add(a)
widths(ws, {"A": 44, "B": 15, "C": 15, "D": 15, "E": 15, "F": 30})

# ================= تحقق من الشاشات =================
ws = sheet("تحقق من الشاشات")
ws["A1"] = "تحقق – الموديل vs شاشات Payment information اللي المالك بعتها (24/11)"; ws["A1"].font = TITLE
header(ws, 3, ["الحجز", "Original rate لليلة", "الخصم (جمع)", "CoinPlus اتحسب؟", "Final rate", "Commission", "PPP", "CoinPlus",
               "payout – الموديل", "payout – Trip", "الفرق", "الضرايب جوه", "صافيك بعد الضرايب"])
samples = [("1BR – 25/11 – Last Minute + XPOS + Diamond", 71, 0.30, 1, 37.72),
           ("2BR – 26/12 – Late Escape + Diamond", 105, 0.30, 0, 60.26),
           ("استوديو – 12/1 – Package + Diamond", 58, 0.25, 1, 33.19)]
for i, (lab, p, d, co, pay) in enumerate(samples):
    rr = 4 + i
    ws.cell(rr, 1, lab)
    ws.cell(rr, 2, p).font = BLUE; ws.cell(rr, 2).number_format = USD
    ws.cell(rr, 3, d).font = BLUE; ws.cell(rr, 3).number_format = PCT
    ws.cell(rr, 4, co).font = BLUE
    ws.cell(rr, 5, f"=B{rr}*(1-C{rr})").number_format = USD
    ws.cell(rr, 6, f"=E{rr}*Comm").number_format = USD
    ws.cell(rr, 7, f"=E{rr}*PPP").number_format = USD
    ws.cell(rr, 8, f"=D{rr}*B{rr}*Coin*(1-Comm)").number_format = USD
    ws.cell(rr, 9, f"=E{rr}-F{rr}-G{rr}-H{rr}").number_format = USD
    ws.cell(rr, 10, pay).font = BLUE; ws.cell(rr, 10).number_format = USD
    ws.cell(rr, 11, f"=I{rr}-J{rr}").number_format = USD
    ws.cell(rr, 12, f"=E{rr}*Tax/(1+Tax)").number_format = USD
    ws.cell(rr, 13, f"=J{rr}-L{rr}").number_format = USD
    boxrow(ws, rr, 13)
ws["A8"] = "الفرق سنتات (تقريب Trip). يعني الموديل بيحسب زي Trip بالظبط. الأسعار دي (71/105/58) هي الأسعار المحمّلة دلوقتي – صافيها 31/51/28 تحت الحد الجديد."
widths(ws, {"A": 42, **{L(c): 12 for c in range(2, 14)}})

# ================= حجوزات Trip الأخيرة =================
ws = sheet("حجوزات Trip الأخيرة")
ws["A1"] = "حجوزات Trip.com من 8 لـ 22 نوفمبر – الـ payout في الـ PMS vs الحد الأدنى الجديد"; ws["A1"].font = TITLE
ws["A2"] = "سعر الـ PMS = الـ payout اللي Trip بيحوّله (اتأكد: حجز B-302 يوم 22/11 = 37.72 = نفس الشاشة). الصافي بعد الضرايب ≈ الـ payout × 0.84 (تقريبي)."
header(ws, 4, ["تاريخ الوصول", "الوحدة", "النوع", "الليالي", "الـ payout $ (PMS)", "السعر المحمّل وقتها", "صافي تقريبي بعد الضرايب", "الحد الأدنى الجديد", "الفرق لليلة"])
fl_by_type = {"STUDIO": "FloorS", "LUXURY STUDIO": "FloorX", "1BR": "FloorOne", "2BR": "FloorTwo"}
for i, (d, u, t, n, rate, bar) in enumerate(bookings):
    rr = 5 + i
    ws.cell(rr, 1, d).number_format = "dd/mm/yyyy"
    ws.cell(rr, 2, u); ws.cell(rr, 3, t); ws.cell(rr, 4, n)
    c = ws.cell(rr, 5, rate); c.number_format = USD; c.font = BLUE
    c = ws.cell(rr, 6, bar); c.number_format = USD0; c.font = BLUE
    ws.cell(rr, 7, f"=E{rr}*(1-Tax/(1+Tax)/(1-Comm-PPP))").number_format = USD
    ws.cell(rr, 8, f"={fl_by_type.get(t, 'FloorS')}").number_format = USD0
    ws.cell(rr, 9, f"=G{rr}-H{rr}").number_format = USD
    boxrow(ws, rr, 9)
br = 4 + len(bookings)
ws.conditional_formatting.add(f"I5:I{br}", CellIsRule(operator="lessThan", formula=["0"], fill=F_RED))
rr = br + 2
ws.cell(rr, 1, "الملخص").font = BOLD
header(ws, rr + 1, ["النوع", "عدد الحجوزات", "ليالي", "متوسط الصافي التقريبي (موزون بالليالي)", "الحد الأدنى الجديد", "حجوزات تحت الحد"])
for i, t in enumerate(["STUDIO", "1BR", "2BR"]):
    q = rr + 2 + i
    ws.cell(q, 1, t)
    ws.cell(q, 2, f'=COUNTIF(C5:C{br},A{q})')
    ws.cell(q, 3, f'=SUMIF(C5:C{br},A{q},D5:D{br})')
    ws.cell(q, 4, f'=IFERROR(SUMPRODUCT((C5:C{br}=A{q})*D5:D{br}*G5:G{br})/C{q},"")').number_format = USD
    ws.cell(q, 5, f"={fl_by_type[t]}").number_format = USD0
    ws.cell(q, 6, f'=SUMPRODUCT((C5:C{br}=A{q})*(G5:G{br}<E{q}))')
    boxrow(ws, q, 6)
widths(ws, {"A": 13, "B": 10, "C": 10, "D": 9, "E": 15, "F": 16, "G": 18, "H": 14, "I": 12})
ws.freeze_panes = "A5"

# ================= الوحدات =================
ws = sheet("الوحدات")
ws["A1"] = "الوحدات – السعر حسب النوع"; ws["A1"].font = TITLE
header(ws, 3, ["الوحدة", "النوع", "أقصى أفراد", "تتسعّر؟ (1/0)", "السعر الأساسي (أرخص يوم)", "ملاحظة"])
order = {"STUDIO": 0, "LUXURY STUDIO": 1, "1BR": 2, "2BR": 3}
units.sort(key=lambda u: (order[u[1]], u[0]))
for i, (u, t, px) in enumerate(units):
    rr = 4 + i
    ws.cell(rr, 1, u); ws.cell(rr, 2, t); ws.cell(rr, 3, px)
    c = ws.cell(rr, 4, 0 if u in NEW_UNITS else 1); c.fill = F_IN
    ws.cell(rr, 5, f"=Base{TYPE_KEY[t]}").number_format = USD0
    if u in NEW_UNITS:
        ws.cell(rr, 6, "وحدة جديدة – لسه مش متأكدين إنها متعرفة على Trip.com في الـ Channel Manager. أسعارها في ملف لوحده.")
    boxrow(ws, rr, 6)
widths(ws, {"A": 10, "B": 16, "C": 11, "D": 13, "E": 18, "F": 80})

# ================= Upload + CSVs =================
HDR = ["Room Type", "From Date", "To Date", "1 Adult", "2 Adults", "3 Adults", "4 Adults", "5 Adults", "6 Adults", "Child Range 1", " Range 2", " Range 3"]
def unit_rows(u, t, px):
    k = TYPE_KEY[t]
    out, cur = [], None
    for d in days:
        p = price(d, k)
        if cur and cur[2] == p:
            cur[1] = d
        else:
            if cur:
                out.append(cur)
            cur = [d, d, p]
    out.append(cur)
    return [[f"{t} {u}", a.isoformat(), b.isoformat()] + [p if n <= px else 0 for n in range(1, 7)] + [0, 0, 0] for a, b, p in out]
main_rows, new_rows = [], []
for u, t, px in units:
    (new_rows if u in NEW_UNITS else main_rows).extend(unit_rows(u, t, px))
ws = sheet("Upload")
ws.sheet_view.rightToLeft = False
for j, h in enumerate(HDR):
    ws.cell(1, 1 + j, h).font = BOLD
for i, row in enumerate(main_rows):
    for j, v in enumerate(row):
        ws.cell(2 + i, 1 + j, v)
widths(ws, {"A": 22, "B": 12, "C": 12})
for path, rows_ in ((CSV_MAIN, main_rows), (CSV_NEW, new_rows)):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(HDR)
        w.writerows(rows_)
wb.calculation.fullCalcOnLoad = True
wb.save(XLSX)

# ---------------- console summary ----------------
print("K", round(K, 6), "CoinRate", CR, "D0", D0, "netf", round(netf(D0), 6), "base", base)
for d0, nm, up, _, bk in SEASONS:
    print(d0, nm, up, {k: rup(base[k] * (1 + up)) for k in base}, "wkend", {k: rup(base[k] * (1 + up) * 1.12) for k in base})
for k in base:
    ts = [tag(price(d, k), k) for d in days]
    print(k, "days", len(ts), ">=10", sum(t >= .1 for t in ts), ">=15", sum(t >= .15 for t in ts), ">=20", sum(t >= .2 for t in ts))
alltag = [min(tag(price(d, k), k) for k in base) for d in days]
runs, cur = [], None
for d, t in zip(days, alltag):
    if cur and cur[2] == t:
        cur[1] = d
    else:
        if cur: runs.append(cur)
        cur = [d, d, t]
runs.append(cur)
print("tag runs (all units):", [(a.strftime('%d/%m'), b.strftime('%d/%m'), t) for a, b, t in runs if t > 0])
print("rows main", len(main_rows), "new", len(new_rows), "bookings", len(bookings))
