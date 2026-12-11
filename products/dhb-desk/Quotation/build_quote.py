# DHB Stays - price quotation (luxury studios + rooftop photos, breakfast package, menu QR)
# Usage: python -I -X utf8 build_quote.py [quote.json] [--no-pdf]
# Edit quote.json (prices, client, dates) then run. Output: out/<number>.html + .pdf
import base64, io, json, pathlib, sys, datetime as dt
import jinja2, segno
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def img(path, width):
    im = Image.open(ROOT / path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def font(path, family, weight, style="normal"):
    b64 = base64.b64encode((ROOT / path).read_bytes()).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};src:url(data:font/ttf;base64,{b64}) format('truetype')}}"


def ar(d):
    return f"{d.day} {MONTHS_AR[d.month - 1]} {d.year}"


def en(d):
    return f"{d.day} {MONTHS_EN[d.month - 1]} {d.year}"


def build(cfg_path):
    q = json.loads(cfg_path.read_text(encoding="utf-8"))
    for u in q["units"]:
        u["package"] = round(u["room"] + q["breakfast_per_person"] * u["guests"])
        u["peak"] = round(u["package"] * q["peak_factor"])
    fonts = "\n".join([
        font("Brand/Fonts/Tajawal-Regular.ttf", "Tajawal", 400),
        font("Brand/Fonts/Tajawal-Medium.ttf", "Tajawal", 500),
        font("Brand/Fonts/Tajawal-Bold.ttf", "Tajawal", 700),
        font("Brand/Fonts/Marcellus-Regular.ttf", "Marcellus", 400),
        font("Brand/Fonts/print/CormorantGaramond-Italic-500.ttf", "Cormorant", 500, "italic"),
    ])
    logo = (ROOT / "Brand/Logos/Vector/DHB-horizontal-copper.svg").read_text(encoding="utf-8")
    logo = logo[logo.index("<svg"):].replace('width="1408" height="476"', 'class="logo" role="img" aria-label="DHB Stays"')
    qr = segno.make(q["menu_url"], error="h").svg_inline(dark="#2E2A27", light="#FFFFFF", scale=6, border=2)
    d, v = dt.date.fromisoformat(q["date"]), dt.date.fromisoformat(q["valid_until"])
    ph = q["photos"]
    ctx = dict(q=q, fonts=fonts, logo=logo, qr=qr, date_ar=ar(d), date_en=en(d), valid_ar=ar(v), valid_en=en(v),
               hero=img(ph["hero"], 2200), lux=[img(p, 1100) for p in ph["lux"]], roof=[img(p, 1200) for p in ph["roof"]])
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE), autoescape=True)
    return q, env.get_template("quote_tpl.html").render(**ctx)


def to_pdf(html_path, pdf_path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.emulate_media(color_scheme="light")
        pg.goto(html_path.as_uri())
        pg.wait_for_timeout(400)
        pg.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=True)
        b.close()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cfg = pathlib.Path(args[0]) if args else HERE / "quote.json"
    q, html = build(cfg)
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    hp = out / f"DHB Quotation {q['number']}.html"
    hp.write_text(html, encoding="utf-8")
    print("html", hp)
    if "--no-pdf" not in sys.argv:
        to_pdf(hp, hp.with_suffix(".pdf"))
        print("pdf ", hp.with_suffix(".pdf"))
    for u in q["units"]:
        print(f"{u['en']:24} room {u['room']:>4}  package {u['package']:>4}  peak {u['peak']:>4}")
