"""Build the Downtown page.
usage: python build.py preview <mono.svg>   -> preview/index.html (local libs + fonts)
       python build.py wp <mono.svg>        -> downtown_wp.html (CDN libs, site fonts), wrapped for a wp:html block
"""
import os
import shutil
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, ".."))
from _ssr import ssr
tpl = open(os.path.join(here, "downtown_tpl.html"), encoding="utf-8").read()
mono = open(sys.argv[2], encoding="utf-8").read()
units = open(os.path.join(here, "units.json"), encoding="utf-8").read()
area = open(os.path.join(here, "area_base.json"), encoding="utf-8").read()   # from area_base_build.py (OpenStreetMap)
pois = open(os.path.join(here, "area_pois.json"), encoding="utf-8").read()   # from area_pois.py


LIVE = "https://dhbstays.net/wp-json/dhb/v1/availability"


def snapshot():
    """public, guest-free booked-night ranges from the live endpoint (preview fallback only)"""
    import urllib.request
    try:
        return urllib.request.urlopen(urllib.request.Request(LIVE, headers={"User-Agent": "dhb-build"}), timeout=30).read().decode("utf-8")
    except Exception as e:
        print("snapshot failed:", e)
        return "null"


def build(fonts, lib, lenis, out, wrap=None, avurl=LIVE, avsnap="null", img="img/", leadurl="", vid="https://dhbstays.net/wp-content/uploads/2026/12/"):
    s = (tpl.replace("%%VID%%", vid).replace("%%IMG%%", img).replace("%%LEADURL%%", leadurl).replace("%%AVURL%%", avurl).replace("%%AVSNAP%%", avsnap).replace("%%MONO%%", mono).replace("%%UNITS%%", units)
            .replace("%%AREA%%", area).replace("%%POI%%", pois).replace("%%FONTS%%", fonts).replace("%%LIB%%", lib).replace("%%LENIS%%", lenis))
    if wrap == "html":
        s = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>DHB Stays — Downtown Cairo (preview)</title></head><body>' + s + '</body></html>')
    elif wrap == "wp":
        # WordPress (wptexturize) treats any "<…>" span as a tag and rewrites "&" inside it to "&#038;",
        # even inside <script> (e.g. "i<n … a&&b … '<rect …>'"), which breaks the JS.
        # So inline scripts ship as base64 (no "<" or "&") and are decoded + run in the browser.
        import re, base64
        s = ssr(s, "heroT", hero_words=True)
        loader = ('<script>(function(){var b=atob("%s"),u=new Uint8Array(b.length);'
                  'for(var i=0;i!==b.length;i++)u[i]=b.charCodeAt(i);(0,eval)(new TextDecoder().decode(u))})()</script>')
        s = re.sub(r"<script>(.*?)</script>",
                   lambda m: loader % base64.b64encode(m.group(1).encode("utf-8")).decode("ascii"), s, flags=re.S)
        s = "<!-- wp:html -->\n" + s + "\n<!-- /wp:html -->"
    path = os.path.join(here, out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\n").write(s)
    print(out, len(s))


if sys.argv[1] == "preview":
    libdir = os.path.join(here, "preview", "lib")
    os.makedirs(libdir, exist_ok=True)
    src = os.path.join(here, "..", "_lib")
    for f in os.listdir(src):
        shutil.copy(os.path.join(src, f), libdir)
    # luxury-studio photos + the same size variants WordPress generates
    from PIL import Image
    imgdir = os.path.join(here, "preview", "img")
    os.makedirs(imgdir, exist_ok=True)
    srcdir = os.path.join(here, "media", "upload")
    for f in os.listdir(srcdir):
        im = Image.open(os.path.join(srcdir, f))
        base = f[:-5]
        im.save(os.path.join(imgdir, f), "WEBP", quality=78)
        for w, h in ((1024, 768), (768, 576), (300, 225)):
            im.resize((w, h), Image.LANCZOS).save(os.path.join(imgdir, "%s-%dx%d.webp" % (base, w, h)), "WEBP", quality=78)
    build("lib/", "lib/", "lib/", "preview/index.html", "html", LIVE, snapshot(), "img/", "")
else:
    build("https://dhbstays.net/wp-content/uploads/2026/01/",
          "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/",
          "https://cdn.jsdelivr.net/npm/lenis@1.1.13/dist/",
          "downtown_wp.html", "wp", "/wp-json/dhb/v1/availability", "null",
          "https://dhbstays.net/wp-content/uploads/2026/11/", "/wp-json/dhb/v1/lead")
