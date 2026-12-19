#!/usr/bin/env python3
"""Render the party cover set (Facebook cover, square post, portrait post) as PNG from one photo.

Usage:
  python tools/design/party/render.py PHOTO.jpg --out output/party/covers \
      [--logo logo.png] [--party "حزب مستقبل وطن"] [--u1 "أمانة"] [--u2 "العمل الجماهيري"] [--city "القاهرة"] \
      [--center 0.5]

--center: vertical position of the people in the photo (0 = top, 1 = bottom), used for cropping.
Without --logo a clear "مكان اللوجو" spot is left. Sizes: 1640x624, 2160x2160, 2160x2700.
"""
import argparse
import tempfile
from pathlib import Path
from urllib.parse import urlencode

import cv2

HERE = Path(__file__).resolve().parent
LAYOUTS = [  # name, layout, css width, css height, photo box w/h
    ("facebook-cover-1640x624", "cover", 820, 312, 480 / 312),
    ("post-square-2160", "sq", 1080, 1080, 1080 / 620),
    ("post-portrait-2160x2700", "pt", 1080, 1350, 1080 / 880),
]


def crop(img, aspect, center):
    h, w = img.shape[:2]
    if w / h > aspect:  # too wide: trim sides
        nw = int(h * aspect); x = (w - nw) // 2
        return img[:, x:x + nw]
    nh = int(w / aspect)
    y = int(min(max(center * h - nh / 2, 0), h - nh))
    return img[y:y + nh]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo"); ap.add_argument("--out", default="output/party/covers")
    ap.add_argument("--logo"); ap.add_argument("--center", type=float, default=0.5)
    for k in ("party", "u1", "u2", "city"):
        ap.add_argument(f"--{k}")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright

    img = cv2.imread(a.photo)
    if img is None:
        raise SystemExit(f"cannot read {a.photo}")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, lay, w, h, aspect in LAYOUTS:
            ph = tmp / f"{lay}.jpg"
            cv2.imwrite(str(ph), crop(img, aspect, a.center), [cv2.IMWRITE_JPEG_QUALITY, 93])
            q = {"l": lay, "photo": ph.as_uri()}
            if a.logo:
                q["logo"] = Path(a.logo).resolve().as_uri()
            q.update({k: getattr(a, k) for k in ("party", "u1", "u2", "city") if getattr(a, k) is not None})
            page = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            page.goto((HERE / "template.html").as_uri() + "?" + urlencode(q))
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(300)
            page.locator("#art").screenshot(path=str(out / f"{name}.png"))
            page.close()
            print(out / f"{name}.png")
        b.close()


if __name__ == "__main__":
    main()
