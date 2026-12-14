"""Build the DHB Stays inner pages (about, contact) from <page>_tpl.html + the shared parts of ../Home Page/home_tpl.html.
usage: python build_page.py <page> preview <mono.svg>  -> preview/<page>/index.html (local libs, images mirrored)
       python build_page.py <page> wp <mono.svg>       -> <page>_wp.html (wp:html block, base64 inline scripts)
Shared parts are cut from the home template by markers, so header/menu/footer/lead form stay identical everywhere.
"""
import os, re, sys, shutil, base64, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, ".."))
from _ssr import ssr
HERO = {"about": "aT", "contact": "cT", "properties": "pT", "availability": "avT"}
page, mode, monof = sys.argv[1], sys.argv[2], sys.argv[3]
TYPE = page[5:] if page.startswith("type-") else None  # type-studio | type-lux | type-1br | type-2br
home = open(os.path.join(here, "..", "Home Page", "home_tpl.html"), encoding="utf-8").read()
tpl = open(os.path.join(here, ("type" if TYPE else page) + "_tpl.html"), encoding="utf-8").read()
mono = open(monof, encoding="utf-8").read()
units = open(os.path.join(here, "..", "Downtown Page", "units.json"), encoding="utf-8").read()
UP = "https://dhbstays.net/wp-content/uploads/"


def cut(a, b, src=home, inc_b=False):
    i = src.index(a); j = src.index(b, i)
    return src[i:j + (len(b) if inc_b else 0)]


parts = {
    "CSS": cut("<style>", "</style>", inc_b=True).replace("/* DHB Stays — Home.", "/* DHB Stays — shared (from home)."),
    "HEADER": cut('  <header class="top" id="topbar">', '  <main id="main">')
        .replace('href="#journal"', 'href="https://dhbstays.net/blog/"'),
    "FOOTER": cut("  <footer>", "</div>\n\n<script"),
    "BOOK": cut('  <section id="book"', "  </main>"),
    "JS_LOCS": cut("const LOCS=[", "const POSTS=["),
    "JS_TILES": cut("const ICON=", "const T={"),
    "JS_T": cut("const T={", "const FAQ=[").replace("const T={", "const BASE_T={", 1),
    # the home film block is not on inner pages: guard it so a missing #filmCover does not stop the page script
    "JS_CORE": cut("let L=(()=>", "function render(){").replace("page_type:'home'", "page_type:PAGE_TYPE")
        .replace("function renderFilm(){", "function renderFilm(){if(!$('#filmCover'))return;", 1)
        .replace("$('#filmCover').addEventListener(", "$('#filmCover')&&$('#filmCover').addEventListener(", 1),
    "NAV_RENDER": cut("  const lk=(l,img)=>", "  $('#steps')"),
    "NAV_BEH": cut("/* menu, lang, fab */", "/* lead form"),
    "LEAD": cut("/* lead form", "render();\n\n/* motion */").replace("unit_type:'home'", "unit_type:PAGE_TYPE"),
    "MOTION_BASE": cut("/* motion */", "const tl=gsap.timeline();"),
}
m = re.search(r"<!--BOOKNUM (\d+)-->", tpl)
if m:
    parts["BOOK"] = parts["BOOK"].replace("08 — ", m.group(1) + " — ", 1)
s = re.sub(r"<!--BOOKNUM \d+-->\n?", "", tpl)
for k, v in parts.items():
    s = s.replace("%%" + k + "%%", v)
assert "%%CSS%%" not in s and "%%HEADER%%" not in s
if TYPE:
    import type_pages
    _req = urllib.request.Request("https://dhbstays.net/wp-json/dhb/v1/listings", headers={"User-Agent": "Mozilla/5.0"})
    _tmap, _cp = type_pages.make(TYPE, __import__("json").loads(units), urllib.request.urlopen(_req, timeout=60).read().decode("utf-8"))
    for k, v in _tmap.items():
        s = s.replace(k, v)


def build(up, fonts, lib, lenis, leadurl, out, wrap, avurl, listurl, listsnap="null", unitsnap="null"):
    o = (s.replace("%%UP%%", up).replace("%%FONTS%%", fonts).replace("%%LIB%%", lib).replace("%%LENIS%%", lenis)
          .replace("%%MONO%%", mono).replace("%%UNITS%%", units).replace("%%LEADURL%%", leadurl)
          .replace("%%AVURL%%", avurl).replace("%%LISTURL%%", listurl)
          .replace("%%LISTSNAP%%", listsnap)
          .replace("%%UNITSNAP%%", unitsnap))
    left = re.findall(r"%%[A-Z_]+%%", o)
    assert not left, left
    if wrap == "html":
        o = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>DHB Stays — ' + page + ' (preview)</title></head><body>' + o + '</body></html>')
    else:
        o = ssr(o, "hT" if TYPE else HERO.get(page))
        loader = ('<script>(function(){var b=atob("%s"),u=new Uint8Array(b.length);'
                  'for(var i=0;i!==b.length;i++)u[i]=b.charCodeAt(i);(0,eval)(new TextDecoder().decode(u))})()</script>')
        o = re.sub(r"<script>(.*?)</script>", lambda m: loader % base64.b64encode(m.group(1).encode("utf-8")).decode("ascii"), o, flags=re.S)
        o = "<!-- wp:html -->\n" + o + "\n<!-- /wp:html -->"
    path = os.path.join(here, out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\n").write(o)
    print(out, len(o))


def snap():
    try:
        req = urllib.request.Request("https://dhbstays.net/wp-json/dhb/v1/listings", headers={"User-Agent": "Mozilla/5.0"})
        return urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    except Exception as e:
        print("listings snapshot failed:", e)
        return "null"


def usnap():
    if page != "unit":
        return "null"
    try:
        uid = os.environ.get("UNIT_ID", "3306")
        req = urllib.request.Request("https://dhbstays.net/wp-json/dhb/v1/unit/" + uid, headers={"User-Agent": "Mozilla/5.0"})
        return urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    except Exception as e:
        print("unit snapshot failed:", e)
        return "null"


if mode == "preview":
    pv = os.path.join(here, "preview", page)
    libdir = os.path.join(pv, "lib")
    os.makedirs(libdir, exist_ok=True)
    src = os.path.join(here, "..", "_lib")
    for f in os.listdir(src):
        shutil.copy(os.path.join(src, f), libdir)
    for rel in sorted(set(re.findall(r"(20\d\d/\d\d/[\w.\-]+\.webp)", s))):
        dst = os.path.join(pv, "img", rel)
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            req = urllib.request.Request(UP + rel, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=90).read()
            open(dst, "wb").write(data)
    build("img/", "lib/", "lib/", "lib/", "", "preview/" + page + "/index.html", "html",
          "https://dhbstays.net/wp-json/dhb/v1/availability", "https://dhbstays.net/wp-json/dhb/v1/listings", snap(), usnap())
else:
    build(UP, "https://dhbstays.net/wp-content/uploads/2026/01/", "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/",
          "https://cdn.jsdelivr.net/npm/lenis@1.1.13/dist/", "/wp-json/dhb/v1/lead", page + "_wp.html", "wp",
          "/wp-json/dhb/v1/availability", "/wp-json/dhb/v1/listings")
