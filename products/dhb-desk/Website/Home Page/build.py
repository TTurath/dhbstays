"""Build the DHB Stays home page (same system as Downtown Page/build.py).
usage: python build.py preview <mono.svg>   -> preview/index.html (local libs, images mirrored into preview/img/)
       python build.py wp <mono.svg>        -> home_wp.html (CDN libs, site uploads), wp:html block with base64 inline script
"""
import os, re, sys, shutil, base64, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, ".."))
from _ssr import ssr
tpl = open(os.path.join(here, "home_tpl.html"), encoding="utf-8").read()
mono = open(sys.argv[2], encoding="utf-8").read()
units = open(os.path.join(here, "..", "Downtown Page", "units.json"), encoding="utf-8").read()
UP = "https://dhbstays.net/wp-content/uploads/"
LIVE = "https://dhbstays.net/wp-json/dhb/v1/availability"


def build(up, fonts, lib, lenis, avurl, leadurl, out, wrap):
    s = (tpl.replace("%%UP%%", up).replace("%%FONTS%%", fonts).replace("%%LIB%%", lib).replace("%%LENIS%%", lenis)
            .replace("%%MONO%%", mono).replace("%%UNITS%%", units).replace("%%AVURL%%", avurl).replace("%%LEADURL%%", leadurl))
    if wrap == "html":
        s = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>DHB Stays — Home (preview)</title></head><body>' + s + '</body></html>')
    else:
        s = ssr(s, "heroT", hero_words=True)
        # wptexturize rewrites "&" inside any "<…>" span, even in <script>: ship inline scripts as base64
        loader = ('<script>(function(){var b=atob("%s"),u=new Uint8Array(b.length);'
                  'for(var i=0;i!==b.length;i++)u[i]=b.charCodeAt(i);(0,eval)(new TextDecoder().decode(u))})()</script>')
        s = re.sub(r"<script>(.*?)</script>", lambda m: loader % base64.b64encode(m.group(1).encode("utf-8")).decode("ascii"), s, flags=re.S)
        s = "<!-- wp:html -->\n" + s + "\n<!-- /wp:html -->"
    path = os.path.join(here, out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\n").write(s)
    print(out, len(s))


if sys.argv[1] == "preview":
    pv = os.path.join(here, "preview")
    libdir = os.path.join(pv, "lib")
    os.makedirs(libdir, exist_ok=True)
    src = os.path.join(here, "..", "_lib")
    for f in os.listdir(src):
        shutil.copy(os.path.join(src, f), libdir)
    for rel in sorted(set(re.findall(r"(20\d\d/\d\d/[\w.\-]+\.webp)", tpl))):
        dst = os.path.join(pv, "img", rel)
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            req = urllib.request.Request(UP + rel, headers={"User-Agent": "Mozilla/5.0"})
            open(dst, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    build("img/", "lib/", "lib/", "lib/", LIVE, "", "preview/index.html", "html")
else:
    build(UP, "https://dhbstays.net/wp-content/uploads/2026/01/", "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/",
          "https://cdn.jsdelivr.net/npm/lenis@1.1.13/dist/", "/wp-json/dhb/v1/availability", "/wp-json/dhb/v1/lead", "home_wp.html", "wp")
