#!/usr/bin/env python3
"""Build assets/stage6-charlie-hang-6-v4.png from a white-background Gemini sheet
(6 hanging frames with a trapeze bar and ropes drawn in).

    python3 tools/build_stage6_hang_v4.py SHEET.jpg [--out assets/stage6-charlie-hang-6-v4.png]

The bar and ropes are removed (the game draws its own), the frames are cut at
the emptiest column, and every frame is scaled by one factor so the straight
frame is 594 px from fist tops to toe tips (kCharlieHangUnit in level6_draw.inc).
"""
import argparse
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("sheet")
ap.add_argument("--out", default="assets/stage6-charlie-hang-6-v4.png")
ap.add_argument("--glove-top", type=int, default=64, help="rows above this are rope")
a = ap.parse_args()
im = Image.open(a.sheet).convert("RGB")
px = np.array(im).astype(int)
mn = px.min(axis=2)
sat = px.max(axis=2) - mn
bg = (mn >= 232) & (sat < 28)
lab, _ = ndi.label(bg)
edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
edge.discard(0)
bgm = np.isin(lab, list(edge))
alpha = ~bgm
# the rope and the bar: grey/brown low-saturation pixels, and everything above the fists
grey = (sat < 40) & (px.max(axis=2) < 175)
alpha[:a.glove_top, :] = False
alpha[:112, :] &= ~grey[:112, :]
alpha = ndi.binary_opening(alpha, iterations=1)
alpha = ndi.binary_erosion(alpha, iterations=1)
lab2, n = ndi.label(alpha)
sizes = ndi.sum(alpha, lab2, range(1, n + 1))
keep = [i + 1 for i, s in enumerate(sizes) if s > 2500]
alpha = np.isin(lab2, keep)
al = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
rgba = im.convert("RGBA")
rgba.putalpha(al)
# frames = connected blobs after a wide dilation (the hat pom-pom floats off the hat)
joined = ndi.binary_dilation(alpha, iterations=22)
flab, fn = ndi.label(joined)
objs = ndi.find_objects(flab)
order = sorted(range(1, fn + 1), key=lambda i: objs[i - 1][1].start)
order = [i for i in order if (flab == i).sum() > 20000]
assert len(order) == 6, f"expected 6 frames, found {len(order)}"
frames = []
for i in order:
    m = alpha & (flab == i)
    ys, xs = np.where(m)
    c = rgba.copy()
    ca = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    c.putalpha(ca)
    frames.append(c.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)))
scale = 594.0 / frames[0].height
frames = [f.resize((max(1, round(f.width * scale)), max(1, round(f.height * scale))), Image.LANCZOS) for f in frames]
pad = 8
cw = max(f.width for f in frames) + 2 * pad
ch = max(f.height for f in frames) + 2 * pad
atlas = Image.new("RGBA", (cw * 6, ch), (0, 0, 0, 0))
for i, f in enumerate(frames):
    atlas.alpha_composite(f, (i * cw + (cw - f.width) // 2, pad))      # hands at the top
atlas.save(a.out)
print("wrote", a.out, "cells", cw, "x", ch, "frame heights", [f.height for f in frames])
