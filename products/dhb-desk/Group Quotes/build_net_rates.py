# DHB Stays - travel-trade net rate sheet for brokers, DMCs and travel agencies (English, 3 A4 pages)
# Usage: python -I -X utf8 build_net_rates.py <net-rates.json> [--no-pdf]   (Arabic: net-rates-2026-27-ar.json -> net_rates_tpl_ar.html)
# Output: out/DHB Travel Trade Net Rates <number>.html + .pdf   (reuses the group-quote look)
import base64, io, json, pathlib, sys, datetime as dt
import jinja2, segno
from PIL import Image, ImageOps, ImageEnhance

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DESK = ROOT.parent                       # apt/ photo folders live on the Desktop next to DHB STAYS


def src(path):
    p = ROOT / path
    return p if p.exists() else DESK / path


def img(path, width, ratio=1.5, phone=False):
    im = ImageOps.exif_transpose(Image.open(src(path))).convert("RGB")
    w, h = im.size
    if w / h > ratio:                    # too wide -> trim sides
        nw = round(h * ratio); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:                                # too tall -> keep the upper-middle band
        nh = round(w / ratio); top = max(0, min(h - nh, round((h - nh) * 0.55))); im = im.crop((0, top, w, top + nh))
    im = im.resize((width, round(width / ratio)), Image.LANCZOS)
    if phone:                            # phone shots: gentle levels + a touch of warmth/brightness
        im = ImageOps.autocontrast(im, cutoff=0.4)
        im = ImageEnhance.Brightness(im).enhance(1.04)
        im = ImageEnhance.Color(im).enhance(1.06)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def font(path, family, weight, style="normal"):
    b64 = base64.b64encode((ROOT / path).read_bytes()).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};src:url(data:font/ttf;base64,{b64}) format('truetype')}}"


AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def short(d, lang="en"):
    if lang == "ar":
        return f"{d.day} {AR_MONTHS[d.month - 1]} {d.year}"
    return d.strftime("%d %b %Y").lstrip("0")


def build(cfg_path):
    q = json.loads(cfg_path.read_text(encoding="utf-8"))
    for u in q["units"]:
        u["peak"] = round(u["rate"] * (1 + q["peak_pct"] / 100))
    fonts = "\n".join([
        font("Brand/Fonts/Tajawal-Regular.ttf", "Body", 400),
        font("Brand/Fonts/Tajawal-Medium.ttf", "Body", 500),
        font("Brand/Fonts/Tajawal-Bold.ttf", "Body", 700),
        font("Brand/Fonts/Marcellus-Regular.ttf", "Marcellus", 400),
        font("Brand/Fonts/print/CormorantGaramond-Italic-500.ttf", "Cormorant", 500, "italic"),
    ])
    logo = (ROOT / "Brand/Logos/Vector/DHB-horizontal-copper.svg").read_text(encoding="utf-8")
    logo = logo[logo.index("<svg"):].replace('width="1408" height="476"', 'class="logo" role="img" aria-label="DHB Stays"')
    qr = lambda u: segno.make(u, error="m").svg_inline(dark="#2E2A27", light="#FFFFFF", scale=6, border=1, omitsize=True)
    ph = q["photos"]
    gal = lambda lst, r=1.5: [(img(p, 1000, ratio=r, phone=p.startswith("apt/")), c) for p, c in lst]
    ctx = dict(q=q, fonts=fonts, logo=logo,
               date=short(dt.date.fromisoformat(q["date"]), q.get("lang", "en")), valid=short(dt.date.fromisoformat(q["valid_until"]), q.get("lang", "en")),
               qr_maps=qr(q["maps_url"]), qr_menu=qr(q["menu_url"]),
               hero=img(ph["hero"][0], 2400, ratio=3.0),
               gallery={u["key"]: gal(ph[u["key"]], 4 / 3) for u in q["units"]},
               facilities=gal(ph["facilities"]))
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE), autoescape=True)
    return q, env.get_template(q.get("template", "net_rates_tpl.html")).render(**ctx)


def to_pdf(html_path, pdf_path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.emulate_media(color_scheme="light")
        pg.goto(html_path.as_uri())
        pg.wait_for_timeout(500)
        pg.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=True)
        b.close()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    q, html = build(pathlib.Path(args[0]))
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    hp = out / f"{q.get('out_name', 'DHB Travel Trade Net Rates ' + q['number'])}.html"
    hp.write_text(html, encoding="utf-8")
    print("html", hp)
    if "--no-pdf" not in sys.argv:
        to_pdf(hp, hp.with_suffix(".pdf"))
        print("pdf ", hp.with_suffix(".pdf"))
