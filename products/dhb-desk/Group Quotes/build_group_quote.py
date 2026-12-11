# DHB Stays - group quotation for travel agencies (English, 2 A4 pages: offer + room & facility photos)
# Usage: python -I -X utf8 build_group_quote.py <quote.json> [--no-pdf]
# Output: out/DHB Group Quotation <number> - <client>.html + .pdf
import base64, io, json, pathlib, sys, datetime as dt
import jinja2, segno
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent


def img(path, width):
    im = Image.open(ROOT / path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def font(path, family, weight, style="normal"):
    b64 = base64.b64encode((ROOT / path).read_bytes()).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};src:url(data:font/ttf;base64,{b64}) format('truetype')}}"


def long(d):
    return d.strftime("%a %d %b %Y").replace(" 0", " ")


def short(d):
    return d.strftime("%d %b %Y").lstrip("0")


def build(cfg_path):
    q = json.loads(cfg_path.read_text(encoding="utf-8"))
    ci, co = dt.date.fromisoformat(q["check_in"]), dt.date.fromisoformat(q["check_out"])
    nights = (co - ci).days
    for r in q["rooms"]:
        r["nights"] = nights
        r["total"] = r["qty"] * r["rate"] * nights
    tot = dict(rooms=sum(r["qty"] for r in q["rooms"]), pax=sum(r["qty"] * r["pax"] for r in q["rooms"]),
               rn=sum(r["qty"] for r in q["rooms"]) * nights, amount=sum(r["total"] for r in q["rooms"]))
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
    ctx = dict(q=q, fonts=fonts, logo=logo, nights=nights, tot=tot, ci=long(ci), co=long(co),
               date=short(dt.date.fromisoformat(q["date"])), valid=short(dt.date.fromisoformat(q["valid_until"])),
               qr_maps=qr(q["maps_url"]), qr_menu=qr(q["menu_url"]),
               hero=img(ph["hero"], 2400),
               studio=[(img(p, 1000), c) for p, c in ph["studio"]],
               facilities=[(img(p, 1000), c) for p, c in ph["facilities"]])
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE), autoescape=True)
    return q, env.get_template("group_quote_tpl.html").render(**ctx)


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
    hp = out / f"DHB Group Quotation {q['number']} - {q['client']}.html"
    hp.write_text(html, encoding="utf-8")
    print("html", hp)
    if "--no-pdf" not in sys.argv:
        to_pdf(hp, hp.with_suffix(".pdf"))
        print("pdf ", hp.with_suffix(".pdf"))
