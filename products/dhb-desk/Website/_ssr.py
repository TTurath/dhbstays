"""Server-side text for the DHB pages (wp mode only).

The pages fill their copy from the JS dictionary T on load. Crawlers that do not run JS
(Bing in part, ChatGPT/OAI-SearchBot, Perplexity…) then see empty headings. This pre-fills every
empty element that has data-i="key" (plus the H1 and the FAQ list) with
    [dhb_en]English[/dhb_en][dhb_ar]Arabic[/dhb_ar]
WPCode snippet 6098 section 7 registers those shortcodes, so WordPress prints only the language of the URL
(/ar/ → Arabic). The page JS still re-renders the same text, so nothing changes for visitors.
Must run on the raw HTML, before the inline scripts are base64-encoded.
"""
import re, html

_STR = r"'((?:[^'\\]|\\.)*)'"
_PAIR = re.compile(r"(?<![\w$.])([A-Za-z_]\w*)\s*:\s*\[\s*" + _STR + r"\s*,\s*" + _STR + r"\s*\]")


def _unjs(s):
    return re.sub(r"\\(u[0-9a-fA-F]{4}|.)", lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] == "u" and len(m.group(1)) == 5
                  else {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), s)


def _block(src, start):
    """text of the {...} object literal that starts at the first '{' at/after start (brace-matched, string-aware)."""
    i = src.index("{", start)
    depth, q, j = 0, None, i
    while j < len(src):
        c = src[j]
        if q:
            if c == "\\":
                j += 2
                continue
            if c == q:
                q = None
        elif c in "'\"`":
            q = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[i + 1:j]
        j += 1
    raise ValueError("unbalanced object")


def parse_T(src):
    T = {}
    for m in re.finditer(r"const (?:BASE_T|T)=(?:\{|Object\.assign\(\{\},BASE_T,\{)", src):
        body = _block(src, m.end() - 1)
        # only top-level pairs: drop nested object/array literals first
        for p in _PAIR.finditer(body):
            T[p.group(1)] = (_unjs(p.group(2)), _unjs(p.group(3)))
    return T


def parse_FAQ(src):
    m = re.search(r"const FAQ=\[", src)
    if not m:
        return []
    i = m.end() - 1
    depth, j, q = 0, i, None
    while j < len(src):
        c = src[j]
        if q:
            if c == "\\":
                j += 2
                continue
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                break
        j += 1
    body = src[i:j + 1]
    item = re.compile(r"\[\s*\[\s*" + _STR + r"\s*,\s*" + _STR + r"\s*\]\s*,\s*\[\s*" + _STR + r"\s*,\s*" + _STR + r"\s*\]\s*\]")
    return [tuple(_unjs(x) for x in it.groups()) for it in item.finditer(body)]


def bi(en, ar):
    return "[dhb_en]" + en + "[/dhb_en][dhb_ar]" + ar + "[/dhb_ar]"


# Sets lang/dir on the page root as soon as the parser reaches it (same rule as the page JS: saved choice,
# browser language, /ar/ path or ?lang=ar). Without it /ar/ paints left to right until the main script runs,
# then everything jumps (CLS 0.38 on /ar/ on 14 Dec 2026).
EARLY_DIR = ("<script>(function(){var r=document.getElementById('dt');if(!r)return;var L=null;"
             "try{L=localStorage.getItem('dhb-lang')}catch(e){}L=L||(/^ar/i.test(navigator.language||'')?'ar':'en');"
             "if(/[?&]lang=ar/.test(location.search)||/\\/ar\\//.test(location.pathname))L='ar';"
             "r.lang=L;r.dir=L==='ar'?'rtl':'ltr'})()</script>")
# Arabic font preloads live in WPCode 6248 (wp_head), picked by device because Google serves phones other file names.


def words(h):
    """same markup the page JS builds for the hero title: every word in <span class="w"><span>…</span></span>"""
    return " ".join('<span class="w"><span>' + w + "</span></span>" for w in h.split(" "))


def ssr(o, hero_key=None, faq_id="faqList", hero_words=False):
    T = parse_T(o)
    n = [0]
    o, k = re.subn(r'(<div class="dt" id="dt"[^>]*>)', lambda m: m.group(1) + EARLY_DIR, o, count=1)
    n[0] += k

    def fill(m):
        tag, attrs, key = m.group(1), m.group(2), m.group(3)
        if key not in T:
            return m.group(0)
        en, ar = T[key]
        if "data-html" not in attrs:
            en, ar = html.escape(en, quote=False), html.escape(ar, quote=False)
        n[0] += 1
        return "<" + tag + attrs + ">" + bi(en, ar) + "</" + tag + ">"

    # empty elements, or elements holding a static fallback (no nested element of the same tag)
    o = re.sub(r'<(\w+)((?:\s[^>]*?)?\sdata-i="(\w+)"[^>]*)>((?:(?!<\1[\s>]).)*?)</\1>', fill, o, flags=re.S)
    if hero_key and hero_key in T:
        o, k = re.subn(r'(<h1 id="heroTitle">)[^<]*(</h1>)', lambda m: m.group(1) + (bi(words(T[hero_key][0]), words(T[hero_key][1])) if hero_words else bi(*T[hero_key])) + m.group(2), o, count=1)
        n[0] += k
    faq = parse_FAQ(o)
    if faq:
        def det(i):  # f = (q_en, q_ar, a_en, a_ar)
            return "".join("<details><summary>" + html.escape(f[i], quote=False) + "</summary><div class=\"a\">"
                           + f[2 + i] + "</div></details>" for f in faq)
        o, k = re.subn(r'(<div[^>]*id="' + faq_id + r'"[^>]*>)(</div>)', lambda m: m.group(1) + bi(det(0), det(1)) + m.group(2), o, count=1)
        n[0] += k
    print("ssr: filled", n[0], "elements,", len(T), "keys,", len(faq), "faq")
    return o
