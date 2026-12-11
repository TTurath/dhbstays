# DHB Stays - partnership proposal for OTi / Openstay (English, 2 A4 pages)
# Usage: python -I -X utf8 build_proposal.py proposal.json [--no-pdf]
# Reuses the image/font/PDF helpers of Group Quotes/build_group_quote.py
import json, math, pathlib, sys, datetime as dt

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "Group Quotes"))
import jinja2, segno  # noqa: E402
from build_group_quote import img, font, short, to_pdf  # noqa: E402


def build(cfg):
    q = json.loads(cfg.read_text(encoding="utf-8"))
    d = q["follower_offer"]["discount"]
    units = [dict(u, std_f=math.floor(u["std"] * (100 - d) / 100), peak_f=math.floor(u["peak"] * (100 - d) / 100)) for u in q["units"]]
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
    ctx = dict(q=q, fonts=fonts, logo=logo, units=units,
               date=short(dt.date.fromisoformat(q["date"])), valid=short(dt.date.fromisoformat(q["valid_until"])),
               qr_web=qr(q["web_url"]), qr_wa=qr(q["wa_url"]), qr_maps=qr(q["maps_url"]),
               hero=img(ph["hero"], 2400),
               studio=[(img(p, 1000), c) for p, c in ph["studio"]],
               facilities=[(img(p, 1000), c) for p, c in ph["facilities"]])
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE), autoescape=True)
    return q, env.get_template("proposal_tpl.html").render(**ctx)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    q, html = build(pathlib.Path(args[0]).resolve())
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    hp = out / f"DHB Stays x OTi Openstay - Partnership Proposal {q['number']}.html"
    hp.write_text(html, encoding="utf-8")
    print("html", hp)
    if "--no-pdf" not in sys.argv:
        to_pdf(hp, hp.with_suffix(".pdf"))
        print("pdf ", hp.with_suffix(".pdf"))
