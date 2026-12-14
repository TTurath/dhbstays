"""Build the Openstay creator landing page (dhbstays.net/openstay/, WP page 6240).
usage: python -I build.py preview <mono.svg> [--refresh]  -> preview/index.html (availability snapshot, form does not send)
       python -I build.py wp <mono.svg> [--refresh]       -> openstay_wp.html (live availability + /wp-json/dhb/v1/lead)
--refresh re-reads every Downtown unit page's photo gallery into units_cache.json.
Creator link for OTi:  https://dhbstays.net/openstay/?ref=CODE&in=YYYY-MM-DD&out=YYYY-MM-DD&g=2&t=lux
Leads: utm_source=openstay, utm_medium=creator, utm_campaign=<code>, unit=<code>, message starts "[Openstay · CODE]".
v1 (12 Dec, rejected by owner) kept as openstay_tpl.v1.html / build.v1.py.
"""
import base64, json, os, re, sys, urllib.request

here = os.path.dirname(os.path.abspath(__file__))
SITE = "https://dhbstays.net"
UP = SITE + "/wp-content/uploads/"
OUT_OF_SERVICE = {"B-301", "B-302", "G-101", "G-603"}   # occupancy report, Dec 2026
PRICE = {"studio": 48, "lux": 69, "1br": 69, "2br": 95}   # owner net 12 Dec 2026 + 5% Openstay fee, rounded up
LUX = [UP + "2026/11/dhb-downtown-luxury-studio-%02d-1024x768.webp" % i for i in range(1, 18)]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dhb-build"}), timeout=60).read().decode("utf-8")


def unit_cache(refresh):
    path = os.path.join(here, "units_cache.json")
    if os.path.exists(path) and not refresh:
        return json.load(open(path, encoding="utf-8"))
    cache = {}
    for l in json.loads(get(SITE + "/wp-json/dhb/v1/listings"))["listings"]:
        if not l.get("code") or "downtown-marouf-cairo" not in l.get("area", []):
            continue
        s = get(l["link"])
        m = re.search(r'id="dhb-unit-data"[^>]*>(.*?)</script>', s, re.S)
        d = json.loads(m.group(1)) if m else {}
        cache[l["code"]] = {"link": l["link"], "ph": [g[0] for g in (d.get("gallery") or [])][:6] or [l["img"]]}
        print("  gallery", l["code"], len(cache[l["code"]]["ph"]))
    json.dump(cache, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return cache


def unit_data(refresh):
    units = json.load(open(os.path.join(here, "..", "Downtown Page", "units.json"), encoding="utf-8"))
    cache = unit_cache(refresh)
    tmap = {u[0]: u[1] for u in units}
    pool = {}
    for c, v in cache.items():
        if c in tmap:
            pool.setdefault(tmap[c], []).extend(v["ph"][:3])
    out, li, oi = [], 0, 0
    for code, t, b, floor, pax, br in units:
        if code in OUT_OF_SERVICE:
            continue
        c = cache.get(code)
        if c:
            ph, link, own = c["ph"], c["link"], 1
        elif t == "lux":
            ph = [LUX[(li * 3 + k) % len(LUX)] for k in range(5)]; li += 1; link, own = "", 0
        else:
            p = pool.get(t, []); ph = [p[(oi * 4 + k) % len(p)] for k in range(min(5, len(p)))]; oi += 1; link, own = "", 0
        out.append({"c": code, "t": t, "b": b, "f": floor, "p": pax, "br": br, "ph": ph, "ln": link, "own": own})
    return out


tpl = open(os.path.join(here, "openstay_tpl.html"), encoding="utf-8").read()
mono = open(sys.argv[2], encoding="utf-8").read()
ud = unit_data("--refresh" in sys.argv)


def fill(avurl, snap, lead):
    return (tpl.replace("%%MONO%%", mono).replace("%%UNITDATA%%", json.dumps(ud, ensure_ascii=False, separators=(",", ":")))
            .replace("%%AVURL%%", avurl).replace("%%AVSNAP%%", snap).replace("%%LEADURL%%", lead)
            .replace("%%PRICE%%", json.dumps(PRICE)))


if sys.argv[1] == "preview":
    snap = get(SITE + "/wp-json/dhb/v1/availability"); json.loads(snap)
    s = fill("", snap, "")
    s = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
         '<title>DHB Stays × Openstay (preview)</title>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600&family=Tajawal:wght@400;500;700&display=swap">'
         '<style>body{margin:0}</style></head><body>' + s + '</body></html>')
    out = os.path.join(here, "preview", "index.html")
else:
    s = fill("/wp-json/dhb/v1/availability", "null", "/wp-json/dhb/v1/lead")
    loader = ('<script>(function(){var b=atob("%s"),u=new Uint8Array(b.length);'
              'for(var i=0;i!==b.length;i++)u[i]=b.charCodeAt(i);(0,eval)(new TextDecoder().decode(u))})()</script>')
    s = re.sub(r"<script>(.*?)</script>", lambda m: loader % base64.b64encode(m.group(1).encode("utf-8")).decode("ascii"), s, flags=re.S)
    s = "<!-- wp:html -->\n" + s + "\n<!-- /wp:html -->"
    out = os.path.join(here, "openstay_wp.html")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8", newline="\n").write(s)
print(out, len(s), "units", len(ud))
