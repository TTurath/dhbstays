"""Turn OSM extracts into a compact SVG basemap + POI list for the Downtown page.
usage: python build_area.py <osm dir> <out json>
"""
import json, math, os, sys, re

LAT, LNG = 30.0516531, 31.2370675
KX = 111320 * math.cos(math.radians(LAT))
KY = 110852
XW, YH = 2300, 1900  # half extents in metres kept in the basemap
D = sys.argv[1]
J = lambda n: json.load(open(os.path.join(D, n + ".json"), encoding="utf-8"))["elements"]


def xy(lat, lon):
    return ((lon - LNG) * KX, -(lat - LAT) * KY)


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1e-9
    imax, dmax = 0, -1
    for i in range(1, len(pts) - 1):
        p = pts[i]
        d = abs(dy * p[0] - dx * p[1] + b[0] * a[1] - b[1] * a[0]) / L if L > 1e-6 else math.hypot(p[0] - a[0], p[1] - a[1])
        if d > dmax:
            imax, dmax = i, d
    if dmax > tol:
        return dp(pts[: imax + 1], tol)[:-1] + dp(pts[imax:], tol)
    return [a, b]


def inside(p, m=0):
    return -XW - m <= p[0] <= XW + m and -YH - m <= p[1] <= YH + m


def path(pts, close=False):
    s = "M" + " ".join("%d %d" % (round(x), round(y)) for x, y in pts)
    s = re.sub(r"M(-?\d+ -?\d+) ", r"M\1L", s, 1) if len(pts) > 1 else s
    return s + ("Z" if close else "")


def clip_runs(pts):
    """split a polyline into runs that are inside the extent (with margin)"""
    runs, cur = [], []
    for p in pts:
        if inside(p, 150):
            cur.append(p)
        else:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
    if len(cur) > 1:
        runs.append(cur)
    return runs


CLS = {
    "major": {"motorway", "trunk", "primary", "motorway_link", "trunk_link", "primary_link"},
    "mid": {"secondary", "tertiary", "secondary_link"},
    "minor": {"residential", "unclassified", "living_street"},
    "ped": {"pedestrian"},
}
roads = {k: [] for k in CLS}
named = {}
for w in J("roads"):
    hw = w["tags"].get("highway")
    k = next((c for c, v in CLS.items() if hw in v), None)
    if not k or "geometry" not in w:
        continue
    pts = [xy(g["lat"], g["lon"]) for g in w["geometry"]]
    if k == "minor" and min(math.hypot(*p) for p in pts) > 1700:
        continue
    for run in clip_runs(pts):
        run = dp(run, 3.5 if k != "minor" else 5)
        roads[k].append(path(run))
    nm = w["tags"].get("name:en") or w["tags"].get("name")
    if nm and k in ("major", "mid", "ped"):
        L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
        named.setdefault(nm, []).append((L, pts, w["tags"].get("name:ar") or w["tags"].get("name")))

water = []
for w in J("water"):
    if "geometry" not in w:
        continue
    pts = [xy(g["lat"], g["lon"]) for g in w["geometry"] if g]
    if w["tags"].get("waterway") == "river":
        for run in clip_runs(pts):
            water.append(("line", path(dp(run, 6))))
    else:
        if len(pts) > 2:
            water.append(("poly", path(dp(pts, 6), True)))

green = []
try:
    for w in J("green"):
        if "geometry" not in w:
            continue
        pts = [xy(g["lat"], g["lon"]) for g in w["geometry"] if g]
        if len(pts) > 3 and any(inside(p) for p in pts):
            green.append(path(dp(pts, 5), True))
except FileNotFoundError:
    pass

metro_lines, stations = [], []
try:
    for e in J("metro"):
        if e["type"] == "way" and "geometry" in e:
            pts = [xy(g["lat"], g["lon"]) for g in e["geometry"] if g]
            for run in clip_runs(pts):
                metro_lines.append(path(dp(run, 6)))
        elif e["type"] == "node":
            p = xy(e["lat"], e["lon"])
            if inside(p):
                stations.append({"n": e["tags"].get("name:en") or e["tags"].get("name"), "a": e["tags"].get("name:ar") or e["tags"].get("name"), "x": round(p[0]), "y": round(p[1]),
                                 "lat": e["lat"], "lng": e["lon"]})
except FileNotFoundError:
    pass

# street labels: longest way of each chosen street, oriented left->right
LABELS = {"Ramsis": "Ramses St", "Talaat Harb": "Talaat Harb St", "26th July": "26th of July St", "Kasr El Nil Street": "Qasr El Nil St", "Champollion": "Champollion St",
          "Mahmoud Bassiouni": "Mahmoud Bassiouni St", "Adly": "Adly St", "Sherif": "Sherif St", "Mohamed Farid": "Mohamed Farid St", "Kornish Al Nil": "Nile Corniche",
          "Al Gala'": "El Galaa St", "Al Tahrir Street": "Tahrir St", "Al Gemhoureya": "Gomhoreya St", "6th October Bridge": "6th of October Bridge", "Qasr Al Nil Bridge": "Qasr El Nil Bridge",
          "Port Said": "Port Said St", "Emad": "Emad El Din St"}
labels = []
seen = set()
for nm, ways in sorted(named.items(), key=lambda kv: -max(w[0] for w in kv[1])):
    disp = next((v for k, v in LABELS.items() if k.lower() in nm.lower()), None)
    if not disp:
        continue
    key = disp
    if key in seen:
        continue
    seen.add(key)
    L, pts, ar = max(ways, key=lambda w: w[0])
    pts = [p for p in pts if inside(p, -120)]
    if len(pts) < 2 or L < 300:
        continue
    if pts[-1][0] < pts[0][0]:
        pts = pts[::-1]
    labels.append({"d": path(dp(pts, 8)), "n": disp, "a": ar})

nile = None
for w in J("water"):
    if w["tags"].get("waterway") == "river" and "geometry" in w:
        for g in w["geometry"]:
            if g:
                p = xy(g["lat"], g["lon"])
                if nile is None or math.hypot(p[0] + 1150, p[1] - 300) < math.hypot(nile[0] + 1150, nile[1] - 300):
                    nile = p
out = {
    "nile": [round(nile[0]), round(nile[1])] if nile else None,
    "ext": [XW, YH],
    "roads": {k: "".join(v) for k, v in roads.items()},
    "water": [w for w in water],
    "green": "".join(green),
    "metro": "".join(metro_lines),
    "stations": stations,
    "labels": labels[:16],
}
s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
open(sys.argv[2], "w", encoding="utf-8").write(s)
print("basemap bytes", len(s), {k: len(v) for k, v in out["roads"].items()}, "water", len(water), "green", len(green), "stations", len(stations), "labels", [l["n"] for l in labels[:14]])
