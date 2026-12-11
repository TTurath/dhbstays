"""Copy + data for the four Downtown unit-type pages (/downtown-cairo/studios/ …), used by build_page.py type-<id>.
All text EN/AR; facts only from the Units Master (units.json), the live listings, area_pois.json and owner-confirmed policies
(check-in 3 PM, check-out 11 AM Downtown, 24/7 reception, luggage storage, laundry, airport transfers, monthly stays)."""
import json, math, os, urllib.request

here = os.path.dirname(os.path.abspath(__file__))
SITE = "https://dhbstays.net"
HOTEL = (30.0516531, 31.2370675)

TYPES = {
    "studio": dict(slug="studios", act="studio", n=["Studio", "استوديو"], pl=["Studios", "استوديوهات"]),
    "lux": dict(slug="luxury-studios", act=None, n=["Luxury studio", "استوديو فاخر"], pl=["Luxury studios", "استوديوهات فاخرة"]),
    "1br": dict(slug="one-bedroom-apartments", act="1-br", n=["One-bedroom apartment", "شقة بغرفة نوم"], pl=["One-bedroom apartments", "شقق بغرفة نوم"]),
    "2br": dict(slug="two-bedroom-apartments", act="2-br", n=["Two-bedroom apartment", "شقة بغرفتي نوم"], pl=["Two-bedroom apartments", "شقق بغرفتي نوم"]),
}

# per-type copy: [en, ar]
COPY = {
    "studio": dict(
        seo=["Studio Apartments in Downtown Cairo | Serviced Studios | DHB Stays", "استوديوهات فندقية مفروشة في وسط البلد بالقاهرة | DHB Stays"],
        desc=["Serviced studio apartments in Downtown Cairo for one or two guests, a short walk from Tahrir Square and the Egyptian Museum, with 24/7 reception and self check-in. Book direct.",
              "استوديوهات فندقية مفروشة في وسط البلد لضيف أو ضيفين، على بُعد خطوات من ميدان التحرير والمتحف المصري، مع استقبال على مدار الساعة ودخول ذاتي. احجز مباشرة."],
        hT=["Studio apartments in <em>Downtown Cairo</em>", "استوديوهات فندقية في <em>وسط البلد</em>"],
        hS=["Open-plan serviced studios for one or two guests, in the two DHB buildings in Marouf, a short walk from Tahrir Square and the Egyptian Museum.",
            "استوديوهات فندقية بمساحة مفتوحة لضيف أو ضيفين، في مبنيي DHB بحي معروف، على بُعد خطوات من ميدان التحرير والمتحف المصري."],
        o1H=["A compact base <em>in the centre</em>", "قاعدة عملية <em>في قلب المدينة</em>"],
        o1P1=["Each studio puts the bed, a work desk and a kitchen corner in one open space, so a short city break or a work trip stays simple. Step outside and you are in Downtown Cairo, with cafés, metro stations and the Egyptian Museum minutes away.",
              "يجمع الاستوديو السرير ومكتب العمل وركن المطبخ في مساحة واحدة مفتوحة، لتبقى الزيارة القصيرة أو رحلة العمل بسيطة. وما إن تخرج حتى تجد نفسك في وسط البلد، حيث المقاهي ومحطات المترو والمتحف المصري على بُعد دقائق."],
        ideal=["Solo travellers, couples and short city breaks", "المسافرون بمفردهم، والأزواج، والزيارات القصيرة"],
        inP=["What you will find in our studios, from the listing details.", "ما ستجده في استوديوهاتنا، وفق تفاصيل الوحدات."],
        faq=[
            [["How many guests can stay in a studio?", "كم عدد الضيوف في الاستوديو؟"], ["Up to two guests. For three or more, look at our one and two bedroom apartments in the same buildings.", "حتى ضيفين. وإذا كنتم ثلاثة أو أكثر، فاطّلعوا على الشقق بغرفة نوم أو بغرفتي نوم في المبنيين نفسيهما."]],
            [["Do the studios have a kitchen?", "هل يوجد مطبخ في الاستوديو؟"], ["Yes, a kitchen corner with a microwave, a mini fridge, a kettle and cooking basics. You can also order from our restaurant and café.", "نعم، ركن مطبخ فيه ميكروويف وثلاجة صغيرة وغلاية وأدوات طهي أساسية، ويمكنك أيضًا الطلب من مطعمنا ومقهانا."]],
        ],
    ),
    "lux": dict(
        seo=["Luxury Studios in Downtown Cairo | New Serviced Studios | DHB Stays", "استوديوهات فاخرة في وسط البلد بالقاهرة | DHB Stays"],
        desc=["Eleven new luxury studios in Downtown Cairo for two guests: walnut panelling, smart TV, work desk and walk-in rain shower, with 24/7 reception. Book direct with DHB Stays.",
              "أحد عشر استوديو فاخرًا جديدًا في وسط البلد لضيفين: تجليد من خشب الجوز وتلفاز ذكي ومكتب للعمل ودُش مطري، مع استقبال على مدار الساعة. احجز مباشرة مع DHB Stays."],
        hT=["Luxury studios in <em>Downtown Cairo</em>", "استوديوهات فاخرة في <em>وسط البلد</em>"],
        hS=["Our newest studios, on the 3rd and 5th floors of building B, with walnut panelling, a smart TV, a work desk and a walk-in rain shower, for two guests.",
            "أحدث استوديوهاتنا في الطابقين الثالث والخامس من المبنى B، بتجليد من خشب الجوز وتلفاز ذكي ومكتب للعمل ودُش مطري، لضيفين."],
        o1H=["A little more, <em>right in the centre</em>", "مستوى أعلى <em>في قلب المدينة</em>"],
        o1P1=["The luxury studios are the most recent addition to DHB Stays Downtown. They keep the open-plan layout of a studio and add upgraded finishes, two beds, a coffee and tea corner and blackout curtains for proper rest after a day in the city.",
              "الاستوديوهات الفاخرة أحدث ما أضافته DHB Stays في وسط البلد. تحافظ على المساحة المفتوحة للاستوديو، وتضيف تشطيبات أرقى وسريرين وركنًا للقهوة والشاي وستائر معتمة لراحة حقيقية بعد يوم في المدينة."],
        ideal=["Couples, longer stays and business trips", "الأزواج، والإقامات الطويلة، ورحلات العمل"],
        inP=["Every luxury studio has the same fit-out.", "التجهيزات نفسها في كل استوديو فاخر."],
        faq=[
            [["How are the luxury studios different from the standard studios?", "ما الفرق بين الاستوديو الفاخر والاستوديو العادي؟"], ["They are newer, with upgraded finishes: walnut panelling, a smart TV, a work desk, a coffee and tea corner and a walk-in rain shower.", "الاستوديوهات الفاخرة أحدث وتشطيباتها أرقى: تجليد من خشب الجوز، وتلفاز ذكي، ومكتب للعمل، وركن للقهوة والشاي، ودُش مطري."]],
            [["Can I book a luxury studio online?", "هل يمكن حجز الاستوديو الفاخر عبر الموقع؟"], ["Send your dates with the form on this page or on WhatsApp and our team confirms availability and the direct price.", "أرسل تواريخك عبر النموذج في هذه الصفحة أو عبر واتساب، وسيؤكد فريقنا التوافر والسعر المباشر."]],
        ],
    ),
    "1br": dict(
        seo=["One-Bedroom Apartments in Downtown Cairo | DHB Stays", "شقق فندقية بغرفة نوم في وسط البلد بالقاهرة | DHB Stays"],
        desc=["One-bedroom apartments in Downtown Cairo for up to three guests, with a separate living room, kitchen and 24/7 reception. Daily or monthly stays.",
              "شقق فندقية مفروشة بغرفة نوم في وسط البلد تتسع حتى 3 ضيوف، بصالة معيشة منفصلة ومطبخ واستقبال على مدار الساعة ودخول ذاتي. إقامة يومية أو شهرية، احجز مباشرة."],
        hT=["One-bedroom apartments in <em>Downtown Cairo</em>", "شقق فندقية بغرفة نوم في <em>وسط البلد</em>"],
        hS=["Furnished one-bedroom apartments in Downtown Cairo, with a separate bedroom and living room for up to three guests, minutes from Tahrir Square.",
            "غرفة نوم منفصلة وصالة معيشة لحد أقصى 3 ضيوف، في مبنيي DHB بحي معروف، على بُعد دقائق من ميدان التحرير."],
        o1H=["Room to live, <em>not just to sleep</em>", "مساحة للعيش، <em>لا للنوم فقط</em>"],
        o1P1=["Our one-bedroom apartments in Downtown Cairo are our most popular layout. Because the bedroom is separate from the living room, one guest can rest while another works or watches TV. In addition, the kitchen makes longer stays easy.",
              "أكثر تصميماتنا طلبًا. غرفة النوم منفصلة عن صالة المعيشة، فيرتاح أحد الضيوف بينما يعمل آخر أو يشاهد التلفاز، ويجعل المطبخ الإقامات الطويلة أسهل."],
        inH=["Inside our one-bedroom apartments in <em>Downtown Cairo</em>", "داخل شققنا بغرفة نوم في <em>وسط البلد</em>"],
        ideal=["Couples with a child, friends and remote work", "الأزواج مع طفل، والأصدقاء، والعمل عن بُعد"],
        inP=["What you will find in our one-bedroom apartments, from the listing details.", "ما ستجده في شققنا بغرفة نوم، وفق تفاصيل الوحدات."],
        faq=[
            [["How many guests can stay in a one-bedroom apartment?", "كم عدد الضيوف في الشقة بغرفة نوم؟"], ["Up to three guests. However, for four guests, look at our two-bedroom apartments.", "حتى 3 ضيوف. وإذا كنتم أربعة، فاطّلعوا على الشقق بغرفتي نوم."]],
            [["Is there a full kitchen?", "هل يوجد مطبخ؟"], ["Yes, with a microwave, a kettle, dishes and cooking basics. Alternatively, you can order from our restaurant and café.", "نعم، فيه ميكروويف وغلاية وأدوات مائدة وأدوات طهي أساسية، ويمكنك أيضًا الطلب من مطعمنا ومقهانا."]],
        ],
    ),
    "2br": dict(
        seo=["Two-Bedroom Apartments in Downtown Cairo | DHB Stays", "شقق فندقية بغرفتي نوم في وسط البلد للعائلات | DHB Stays"],
        desc=["Two-bedroom apartments in Downtown Cairo for families and groups of up to four, with a living room, kitchen and 24/7 reception. Daily or monthly stays.",
              "شقق فندقية مفروشة بغرفتي نوم في وسط البلد للعائلات والمجموعات الصغيرة حتى 4 ضيوف، بصالة معيشة ومطبخ واستقبال على مدار الساعة. إقامة يومية أو شهرية، احجز مباشرة."],
        hT=["Two-bedroom apartments in <em>Downtown Cairo</em>", "شقق فندقية بغرفتي نوم في <em>وسط البلد</em>"],
        hS=["Furnished two-bedroom apartments in Downtown Cairo for families and small groups of up to four, with a shared living room, one on each floor of building G.",
            "غرفتا نوم وصالة معيشة مشتركة للعائلات والمجموعات الصغيرة حتى 4 ضيوف، بشقة واحدة في كل طابق من المبنى G."],
        o1H=["Space for the <em>whole group</em>", "مساحة تتسع <em>للجميع</em>"],
        o1P1=["Our two-bedroom apartments in Downtown Cairo give everyone their own room, while the living room and kitchen keep the group together. As a result, it is the easiest way for a family to stay in the centre of Cairo with a hotel team downstairs.",
              "غرفتا النوم تمنحان كل فرد خصوصيته، وتجمع صالة المعيشة والمطبخ الأسرة في مكان واحد. إنها أسهل طريقة لتقيم العائلة في قلب القاهرة مع فريق فندقي في الطابق الأرضي."],
        inH=["Inside our two-bedroom apartments in <em>Downtown Cairo</em>", "داخل شققنا بغرفتي نوم في <em>وسط البلد</em>"],
        ideal=["Families and groups of friends", "العائلات ومجموعات الأصدقاء"],
        inP=["What you will find in our two-bedroom apartments, from the listing details.", "ما ستجده في شققنا بغرفتي نوم، وفق تفاصيل الوحدات."],
        faq=[
            [["How many guests can stay in a two-bedroom apartment?", "كم عدد الضيوف في الشقة بغرفتي نوم؟"], ["Up to four guests. For bigger groups, however, we can offer neighbouring apartments, so just send your dates.", "حتى 4 ضيوف. وللمجموعات الأكبر يمكننا توفير شقق متجاورة، فقط أرسل لنا تواريخك."]],
            [["Is it suitable for families?", "هل تناسب العائلات؟"], ["Yes. Two bedrooms, a living room and a kitchen, and in addition our reception team is available day and night.", "نعم، غرفتا نوم وصالة معيشة ومطبخ، مع فريق استقبال متاح ليلًا ونهارًا."]],
        ],
    ),
}

COMMON_FAQ = [
    [["What time is check-in and check-out?", "ما موعد تسجيل الوصول والمغادرة؟"], ["Check-in is from 3 PM with smart self check-in, and check-out is by 11 AM. If you arrive early, we keep your luggage for free.", "تسجيل الوصول بدءًا من الساعة 3 عصرًا بنظام الدخول الذاتي الذكي، والمغادرة حتى الساعة 11 صباحًا. وإذا وصلت مبكرًا، نحفظ أمتعتك مجانًا."]],
    [["Can I stay for a month?", "هل تتوفر إقامة شهرية؟"], ["Yes. Send your dates and we will reply with a monthly price.", "نعم، أرسل لنا تواريخك وسنرد عليك بسعر الإقامة الشهرية."]],
    [["How do I book?", "كيف أحجز؟"], ["Send the form on this page or message us on WhatsApp. Our team confirms availability and the direct price before anything is charged.", "أرسل النموذج في هذه الصفحة أو راسلنا عبر واتساب، وسيؤكد فريقنا التوافر والسعر المباشر قبل أي دفع."]],
]

P2 = ["Every unit is looked after by the same reception team as our hotel floors: smart self check-in from 3 PM, free luggage storage, housekeeping on request, laundry and airport transfers.",
      "يخدم كل وحدة فريق الاستقبال نفسه في الطوابق الفندقية: دخول ذاتي ذكي بدءًا من الساعة 3 عصرًا، وحفظ مجاني للأمتعة، وتنظيف عند الطلب، وخدمة غسيل، وتوصيل من المطار وإليه."]

AMEN = [  # listing amenity → label EN/AR (only the ones we are happy to show)
    ("Air conditioning", "Air conditioning", "تكييف"), ("Wifi", "Wi-Fi", "إنترنت لاسلكي (Wi-Fi)"), ("TV", "TV", "تلفاز"),
    ("Kitchen", "Kitchen", "مطبخ"), ("Cooking basics", "Cooking basics", "أدوات طهي أساسية"), ("Microwave", "Microwave", "ميكروويف"),
    ("Mini fridge", "Mini fridge", "ثلاجة صغيرة"), ("Hot water kettle", "Kettle", "غلاية"), ("Dishes and silverware", "Dishes and cutlery", "أدوات المائدة"),
    ("Dedicated workspace", "Work desk", "مكتب للعمل"), ("Hair dryer", "Hair dryer", "مجفف شعر"), ("Bed linens", "Bed linen", "مفروشات السرير"),
    ("Shower gel", "Toiletries", "مستلزمات الاستحمام"), ("Room-darkening shades", "Blackout curtains", "ستائر معتمة"), ("Heating", "Heating", "تدفئة"),
    ("Elevator", "Lift", "مصعد"), ("Self check-in", "Smart self check-in", "دخول ذاتي ذكي"), ("Luggage dropoff allowed", "Free luggage storage", "حفظ مجاني للأمتعة"),
    ("Long term stays allowed", "Monthly stays", "إقامة شهرية"), ("Hangers", "Wardrobe and hangers", "خزانة وعلّاقات"),
]
LUX_FEAT = [["Two beds", "سريران"], ["Smart TV", "تلفاز ذكي"], ["Work desk", "مكتب للعمل"], ["Coffee and tea corner", "ركن للقهوة والشاي"],
            ["Walk-in rain shower", "دُش مطري"], ["Air conditioning", "تكييف"], ["Blackout curtains", "ستائر معتمة"], ["Hotel linen", "مفروشات فندقية"],
            ["Smart self check-in", "دخول ذاتي ذكي"], ["Free luggage storage", "حفظ مجاني للأمتعة"]]

NEAR = ["Koshary Abou Tarek", "Nasser · Lines 1 & 3", "Talaat Harb Mall", "Groppi", "Café Riche", "Egyptian Museum", "Nile Corniche at Maspero",
        "Tahrir Square", "Qasr El Nil Bridge", "Cairo Tower", "Museum of Islamic Art", "Khan el-Khalili", "Cairo Citadel", "Giza Pyramids",
        "Grand Egyptian Museum", "Cairo International Airport"]


def js(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ") + "'"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def get(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8"))


def dist(p):
    R = 6371000
    f1, f2 = math.radians(HOTEL[0]), math.radians(p[0])
    dl, df = math.radians(p[1] - HOTEL[1]), f2 - f1
    return 2 * R * math.asin(math.sqrt(math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2))


def fmt_d(m, ar):
    if m < 1000:
        v = int(round(m / 10.0) * 10)
        return ("%d م" % v) if ar else ("%d m" % v)
    v = ("%.1f" % (m / 1000)).rstrip("0").rstrip(".")
    return (v + " كم") if ar else (v + " km")


def ar_guests(n):
    return {1: "ضيف واحد", 2: "ضيفين"}.get(n, "%d ضيوف" % n)


def ar_units(n):
    return {1: "وحدة واحدة", 2: "وحدتان"}.get(n, "%d %s" % (n, "وحدات" if 3 <= n <= 10 else "وحدة"))


def page_url(tid, ar=False):
    return SITE + ("/ar" if ar else "") + "/downtown-cairo/" + TYPES[tid]["slug"] + "/"


def make(tid, units, listings_json):
    """returns the placeholder map for type_tpl.html"""
    ty, cp = TYPES[tid], COPY[tid]
    U = [u for u in units if u[1] == tid]          # [code, type, building, floor, guests, bedrooms]
    n, pax = len(U), max(u[4] for u in U)
    floors = sorted(set(u[3] for u in U))
    blds = sorted(set(u[2] for u in U))
    L = (json.loads(listings_json)["listings"] if listings_json and listings_json != "null" else [])
    byc = {x["code"]: x for x in L if x.get("code") and "downtown-marouf-cairo" in x.get("area", []) and ty["act"] in x.get("act", [])} if ty["act"] else {}
    det = {}
    for c, x in byc.items():
        try:
            det[c] = get(SITE + "/wp-json/dhb/v1/unit/%d" % x["id"])
        except Exception as e:
            print("unit fetch failed", c, e)

    # features: amenities present in >= 75% of this type's listings
    if tid == "lux":
        feats = LUX_FEAT
    else:
        cnt = {}
        for d in det.values():
            for f in set(d.get("features", [])):
                cnt[f] = cnt.get(f, 0) + 1
        feats = [[e, a] for k, e, a in AMEN if cnt.get(k, 0) >= 0.75 * max(1, len(det))]
        for extra in (["Smart self check-in", "دخول ذاتي ذكي"], ["Free luggage storage", "حفظ مجاني للأمتعة"]):
            if extra not in feats:
                feats.append(extra)

    # photos
    if tid == "lux":
        gal = [(SITE + "/wp-content/uploads/2026/11/dhb-downtown-luxury-studio-%02d-1024x768.webp" % i, "Luxury studio at DHB Stays Downtown Cairo, photo %d" % i) for i in (1, 2, 3, 4, 14, 15)]
        hero = (SITE + "/wp-content/uploads/2026/11/dhb-downtown-luxury-studio-05-1024x768.webp", "Luxury studio with two beds and walnut panelling at DHB Stays Downtown Cairo")
    else:
        gal, seen = [], set()
        for c in sorted(det):
            g = det[c].get("gallery") or []
            for im in g[1:3]:
                if im[0] not in seen and len(gal) < 6:
                    seen.add(im[0]); gal.append((im[0], "%s %s at DHB Stays Downtown Cairo, photo %d" % (ty["n"][0], c, len(gal) + 1)))
        first = sorted(det)[0] if det else None
        hero = (det[first]["gallery"][0][0], "%s %s at DHB Stays Downtown Cairo" % (ty["n"][0], first)) if first else (gal[0] if gal else ("", ""))

    # unit cards (crawlable links to every unit page of this type)
    def cards(ar):
        i = 1 if ar else 0
        if tid == "lux":
            txt = (["Eleven luxury studios on the 3rd and 5th floors of building B. They are not bookable online yet: send your dates and we confirm the studio and the direct price.",
                    "أحد عشر استوديو فاخرًا في الطابقين الثالث والخامس من المبنى B. لا يتوفر حجزها عبر الموقع بعد: أرسل تواريخك وسنؤكد لك الاستوديو والسعر المباشر."][i])
            return ('<div class="lxnote"><p>' + txt + '</p><a class="pill pill-copper" href="#book">' + ["Request a luxury studio", "اطلب استوديو فاخرًا"][i] + '</a></div>')
        out = []
        for u in sorted(U, key=lambda u: (u[3], u[0])):
            x = byc.get(u[0])
            if not x:
                continue
            fl = ("Building %s · floor %d" % (u[2], u[3])) if not ar else ("المبنى %s · الطابق %d" % (u[2], u[3]))
            gs = ("Up to %d guests" % u[4]) if not ar else ("حتى " + ar_guests(u[4]))
            out.append('<a class="ucard" href="%s" data-code="%s"><span class="ph"><img src="%s" alt="%s %s, DHB Stays Downtown Cairo" loading="lazy" decoding="async"></span>'
                       '<span class="bd"><b>%s</b><span>%s</span><span>%s</span><em>%s</em></span></a>'
                       % (x["link"], u[0], x["img"], ty["n"][0], u[0], u[0], gs, fl, ["View the unit →", "عرض الوحدة ←"][i]))
        return '<div class="ucards">' + "".join(out) + "</div>"

    listed = len([u for u in U if u[0] in byc])

    # nearby
    pois = {p["n"]: p for p in json.load(open(os.path.join(here, "..", "Downtown Page", "area_pois.json"), encoding="utf-8"))}
    near = [(pois[k]["n"].replace(" · Lines 1 & 3", " metro station (lines 1 and 3)"), pois[k]["a"].replace("ناصر · خط ١ و٣", "محطة مترو ناصر (الخطان 1 و3)"), dist((pois[k]["lat"], pois[k]["lng"])))
            for k in NEAR if k in pois]

    def near_html(ar):
        return "".join("<li>%s<span>%s</span></li>" % (esc(a if ar else e), fmt_d(m, ar)) for e, a, m in near)

    def others(ar):
        i = 1 if ar else 0
        o = []
        for k, t in TYPES.items():
            if k == tid:
                continue
            uu = [u for u in units if u[1] == k]
            o.append('<a href="%s"><b>%s</b><span>%s</span><em>%s</em></a>' % (
                page_url(k), t["pl"][i],
                ("%d units · up to %d guests" % (len(uu), max(u[4] for u in uu))) if not ar else (ar_units(len(uu)) + " · حتى " + ar_guests(max(u[4] for u in uu))),
                ["See them →", "شاهدها ←"][i]))
        o.append('<a href="%s/downtown-cairo/"><b>%s</b><span>%s</span><em>%s</em></a>' % (
            SITE, ["Downtown Cairo, all units", "وسط البلد، كل الوحدات"][i],
            ["Live availability for every unit type", "التوافر المباشر لكل أنواع الوحدات"][i], ["Open →", "افتح ←"][i]))
        return "".join(o)

    def facts(ar):
        i = 1 if ar else 0
        rows = [
            (["Guests", "الضيوف"][i], ("Up to %d" % pax) if not ar else ("حتى " + ar_guests(pax))),
            (["Bedrooms", "غرف النوم"][i], [{"studio": "Open plan", "lux": "Open plan", "1br": "1", "2br": "2"}[tid], {"studio": "مساحة مفتوحة", "lux": "مساحة مفتوحة", "1br": "1", "2br": "2"}[tid]][i]),
            (["Units", "عدد الوحدات"][i], str(n)),
            (["Building", "المبنى"][i], " · ".join(blds)),
            (["Floors", "الطوابق"][i], "، ".join(map(str, floors)) if ar else ", ".join(map(str, floors))),
            (["Check-in", "تسجيل الوصول"][i], ["From 3 PM", "بدءًا من 3 عصرًا"][i]),
            (["Check-out", "المغادرة"][i], ["By 11 AM", "حتى 11 صباحًا"][i]),
            (["Reception", "الاستقبال"][i], ["24/7", "على مدار الساعة"][i]),
        ]
        return "".join("<div><dt>%s</dt><dd>%s</dd></div>" % r for r in rows)

    def chips(ar):
        i = 1 if ar else 0
        c = [("Up to %d guests" % pax) if not ar else ("حتى " + ar_guests(pax)), ("%d %s" % (n, ty["pl"][i].lower())) if not ar else ar_units(n),
             ["Check-in from 3 PM", "الوصول من 3 عصرًا"][i], ["24/7 reception", "استقبال على مدار الساعة"][i]]
        return "".join("<span>%s</span>" % x for x in c)

    bc = lambda ar: ('<a href="%s/">%s</a><i>/</i><a href="%s/downtown-cairo/">%s</a><i>/</i><span>%s</span>'
                     % (SITE, ["Home", "الرئيسية"][ar], SITE, ["Downtown Cairo", "وسط البلد"][ar], ty["pl"][ar]))

    pt = {
        "bc": [bc(0), bc(1)],
        "hK": ["Downtown Cairo · " + ty["pl"][0], "وسط البلد · " + ty["pl"][1]],
        "hT": cp["hT"], "hS": cp["hS"], "hChips": [chips(False), chips(True)],
        "ctaAv": ["Check availability", "اعرض المتاح"] if tid != "lux" else ["Request your dates", "أرسل تواريخك"],
        "ctaWa": ["Ask on WhatsApp", "اسأل عبر واتساب"],
        "waMsg": ["Hello DHB Stays, I would like to ask about your %s in Downtown Cairo." % ty["pl"][0].lower(), "مرحبًا DHB Stays، أود الاستفسار عن %s في وسط البلد." % ty["pl"][1]],
        "liveA": ["Tonight:", "الليلة:"], "liveB": ["of", "من"], "liveC": ["free", "متاحة"], "freeT": ["Free tonight", "متاحة الليلة"],
        "o1K": ["OVERVIEW", "نظرة عامة"], "o1H": cp["o1H"], "o1P1": cp["o1P1"], "o1P2": P2,
        "ideal": ["<b>Ideal for</b>" + cp["ideal"][0], "<b>لمن تناسب؟</b>" + cp["ideal"][1]],
        "facts": [facts(False), facts(True)],
        "inK": ["INSIDE", "التجهيزات"], "inH": cp.get("inH", ["What is <em>inside</em>", "ما الذي <em>ستجده</em>"]), "inP": cp["inP"],
        "feats": ["".join("<li>%s</li>" % esc(f[0]) for f in feats), "".join("<li>%s</li>" % esc(f[1]) for f in feats)],
        "gK": ["PHOTOS", "الصور"], "gH": ["A look <em>inside</em>", "نظرة <em>من الداخل</em>"],
        "uK": ["THE UNITS", "الوحدات"],
        "uH": (["Choose your <em>unit</em>", "اختر <em>وحدتك</em>"] if tid != "lux" else ["Eleven new <em>studios</em>", "أحد عشر <em>استوديو جديدًا</em>"]),
        "uP": ([("%d of our %d %s have their own page with photos, amenities and a live calendar. For the others, send your dates and we will reply." % (listed, n, ty["pl"][0].lower())),
                ("%d من أصل %d لها صفحة خاصة تضم الصور والتجهيزات والتقويم المباشر، وللوحدات الأخرى أرسل تواريخك وسنرد عليك." % (listed, n))]
               if tid != "lux" else ["Photos are of one of the studios; all eleven share the same fit-out.", "الصور لأحد الاستوديوهات، وكل الاستوديوهات الأحد عشر بالتجهيزات نفسها."]),
        "ulist": [cards(False), cards(True)],
        "arK": ["THE AREA", "المنطقة"], "arH": ["Downtown Cairo <em>on foot</em>", "وسط البلد <em>سيرًا على الأقدام</em>"],
        "arP": ["The DHB buildings are in Marouf, between Tahrir Square and Talaat Harb. Much of central Cairo is a walk away.",
                "يقع مبنيا DHB في حي معروف بين ميدان التحرير وشارع طلعت حرب، ومعظم معالم وسط القاهرة على مسافة سير."],
        "near": [near_html(False), near_html(True)],
        "nearNote": ["Straight-line distances from the hotel; walking routes are a little longer.", "المسافات بخط مستقيم من الفندق، ومسافة السير الفعلية أطول قليلًا."],
        "otK": ["OTHER UNIT TYPES", "أنواع وحدات أخرى"], "otH": ["More ways to stay <em>Downtown</em>", "خيارات أخرى للإقامة <em>في وسط البلد</em>"],
        "others": [others(False), others(True)],
        "fK": ["QUESTIONS", "أسئلة شائعة"], "fH": ["Good to <em>know</em>", "معلومات <em>تهمك</em>"],
    }
    if tid != "lux" and listed == n:
        pt["uP"] = ["Each of our %d %s has its own page with photos, amenities and a live calendar." % (n, ty["pl"][0].lower()),
                    "لكل وحدة صفحة خاصة تضم الصور والتجهيزات والتقويم المباشر."]

    faq = cp["faq"] + COMMON_FAQ
    ld = {
        "@context": "https://schema.org", "@type": "Accommodation" if tid not in ("studio", "lux") else "Room",
        "name": ty["pl"][0] + " at DHB Stays Downtown Cairo", "url": page_url(tid),
        "description": cp["desc"][0], "image": [hero[0]] + [g[0] for g in gal[:3]],
        "occupancy": {"@type": "QuantitativeValue", "maxValue": pax},
        "numberOfRooms": {"studio": 1, "lux": 1, "1br": 2, "2br": 3}[tid],
        "amenityFeature": [{"@type": "LocationFeatureSpecification", "name": f[0], "value": True} for f in feats],
        "containedInPlace": {"@type": "LodgingBusiness", "name": "DHB Stays - Downtown Cairo", "url": SITE + "/downtown-cairo/", "telephone": "+201202984444",
                             "address": {"@type": "PostalAddress", "streetAddress": "43 Abd El-Hameed Saeed St, Marouf", "addressLocality": "Cairo", "addressCountry": "EG"},
                             "checkinTime": "15:00", "checkoutTime": "11:00"},
    }
    ldj = json.dumps(ld, ensure_ascii=False).replace("&", " and ").replace("</", "<\\/")
    return {
        "%%TID%%": tid,
        "%%PT%%": ",\n".join(" %s:[%s,%s]" % (k, js(v[0]), js(v[1])) for k, v in pt.items()),
        "%%FAQ%%": ",\n".join(" [[%s,%s],[%s,%s]]" % (js(q[0]), js(q[1]), js(a[0]), js(a[1])) for q, a in faq),
        "%%GAL%%": "".join('<figure><img src="%s" alt="%s" loading="lazy" decoding="async"></figure>' % (u, esc(a)) for u, a in gal),
        "%%HERO%%": hero[0], "%%HEROALT%%": esc(hero[1]),
        "%%LD%%": '<script type="application/ld+json">' + ldj + "</script>",
    }, cp
