#!/usr/bin/env python3
"""Straighten a group photo: level it, make building verticals vertical, upscale and tone it gently.
No AI and no face changes: only one perspective warp (Lanczos), mild levels and mild sharpening.

Usage:
  python tools/design/party/straighten.py IN.jpg OUT.jpg --left X_TOP,X_BOTTOM --right X_TOP,X_BOTTOM [--scale 2]

--left / --right: where one straight vertical line (wall edge, window frame) on each side of the photo
crosses the TOP (y=0) and the BOTTOM (y=height) of the original image, in original pixels. Measure two
points on the edge and extend them, or read them off an image viewer. Without them only upscale + tone run.
"""
import argparse

import cv2
import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--left"); ap.add_argument("--right")
    ap.add_argument("--scale", type=float, default=2.0)
    a = ap.parse_args()
    src = cv2.imread(a.src)
    if src is None:
        raise SystemExit(f"cannot read {a.src}")
    h, w = src.shape[:2]
    S = a.scale
    if a.left and a.right:
        A0, A1 = map(float, a.left.split(",")); B0, B1 = map(float, a.right.split(","))
        ta, tb = (A0 + A1) / 2, (B0 + B1) / 2
        s = np.float32([[A0, 0], [B0, 0], [A1, h], [B1, h]])
        d = np.float32([[ta, 0], [tb, 0], [ta, h], [tb, h]]) * S
        H = cv2.getPerspectiveTransform(s, d)
    else:
        H = np.float32([[S, 0, 0], [0, S, 0], [0, 0, 1]])
    out = cv2.warpPerspective(src, H, (int(w * S), int(h * S)), flags=cv2.INTER_LANCZOS4,
                              borderMode=cv2.BORDER_REFLECT_101)
    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    L = lab[..., 0].astype(np.float32)
    lo, hi = np.percentile(L, [0.3, 99.8])
    L = np.clip((L - lo) * 255 / max(hi - lo, 1), 0, 255).astype(np.uint8)
    clahe = cv2.createCLAHE(clipLimit=1.3, tileGridSize=(8, 8))
    lab[..., 0] = cv2.addWeighted(L, 0.7, clahe.apply(L), 0.3, 0)
    out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    out = cv2.addWeighted(out, 1.35, cv2.GaussianBlur(out, (0, 0), 2.0), -0.35, 0)
    cv2.imwrite(a.dst, out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f"{a.dst}: {out.shape[1]}x{out.shape[0]}")


if __name__ == "__main__":
    main()
