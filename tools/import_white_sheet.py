#!/usr/bin/env python3
"""Key a sprite sheet drawn on a white background and split it into N equal cells.
    python3 tools/import_white_sheet.py SHEET.png OUTDIR --frames 5 [--thresh 228]
Writes OUTDIR/s1-atlas.png + s1-atlas.json (cell size) for tools/build_stage1_riders_v3.py.
"""
import argparse, json, os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("sheet"); ap.add_argument("out")
ap.add_argument("--frames", type=int, default=5)
ap.add_argument("--thresh", type=int, default=228)
a = ap.parse_args()
im = Image.open(a.sheet).convert("RGB")
px = np.array(im).astype(int)
mn = px.min(axis=2); sat = px.max(axis=2) - mn
bg = (mn >= a.thresh) & (sat < 28)
lab, _ = ndi.label(bg)
edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1]); edge.discard(0)
bgm = np.isin(lab, list(edge))
alpha = (~bgm).astype(np.uint8) * 255
alpha = ndi.binary_opening(alpha > 0, iterations=1)           # drop specks
alpha = ndi.binary_erosion(alpha, iterations=1)               # shave the white halo
al = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
rgba = im.convert("RGBA"); rgba.putalpha(al)
# split at the emptiest column near each expected frame boundary (tails of neighbours overlap)
W = im.width; cnt = alpha.sum(axis=0)
x0s = np.where(alpha.any(axis=0))[0]; lo, hi = x0s[0], x0s[-1] + 1
cuts = [lo]
for k in range(1, a.frames):
    e = lo + (hi - lo) * k // a.frames
    r = range(max(e - 60, cuts[-1] + 60), min(e + 60, W))
    cuts.append(min(r, key=lambda x: cnt[x]))
cuts.append(hi)
groups = [(cuts[i], cuts[i + 1] - 1) for i in range(a.frames)]
print("groups", [(int(x), int(y)) for x, y in groups])
frames = []
for x0, x1 in groups:
    f = rgba.crop((x0, 0, x1 + 1, im.height))
    frames.append(f.crop(f.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()))
cw = max(f.width for f in frames) + 16; ch = max(f.height for f in frames) + 16
atlas = Image.new("RGBA", (cw * len(frames), ch), (0, 0, 0, 0))
for i, f in enumerate(frames):
    atlas.alpha_composite(f, (i * cw + (cw - f.width) // 2, ch - 8 - f.height))
os.makedirs(a.out, exist_ok=True)
atlas.save(os.path.join(a.out, "s1-atlas.png"))
json.dump({"cell": [cw, ch], "columns": len(frames), "rows": 1}, open(os.path.join(a.out, "s1-atlas.json"), "w"))
print("cell", cw, ch)
