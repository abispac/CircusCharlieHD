#!/usr/bin/env python3
"""Build assets/stage6-kiss-6-v4.png: the partner and the cartoon Charlie.

    python3 tools/build_stage6_kiss_v4.py --work DIR

DIR holds kiss3-atlas.png and kiss3-atlas.json from tools/import_sprites.py
run on the Gemini sheet art/source/incoming/stage6-kiss-gemini-v3.jpeg
(--chroma --rows 2).  The sheet has six separated pairs in a 2x3 grid; the
importer finds the clown and the woman as separate frames, so the frames of
each pair are put back together at their sheet positions.  Cells: side by
side, she leans in, the peck, the blush (two cells), both waving.  Every cell
has Charlie's middle on its centre and both their feet on the baseline.
"""
import argparse
import json
import os

from PIL import Image

PAIRS = [((0, 1), 0), ((2, 3), 2), ((4,), 4), ((5, 6), 5), ((7, 8), 7), ((9, 10), 10)]
PAD = 8


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/w")
    ap.add_argument("--out", default="assets/stage6-kiss-6-v4.png")
    a = ap.parse_args()
    atlas = Image.open(os.path.join(a.work, "kiss3-atlas.png")).convert("RGBA")
    meta = json.load(open(os.path.join(a.work, "kiss3-atlas.json")))
    cw, ch = meta["cell"]
    frames = {}
    for f in meta["frames"]:
        cell = atlas.crop((f["index"] * cw, 0, (f["index"] + 1) * cw, ch))
        box = cell.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        frames[f["index"]] = (cell.crop(box), f["source"])
    comps = []
    for ids, charlie in PAIRS:
        x0 = min(frames[i][1][0] for i in ids)
        y0 = min(frames[i][1][1] for i in ids)
        x1 = max(frames[i][1][2] for i in ids)
        y1 = max(frames[i][1][3] for i in ids)
        img = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        for i in ids:
            im, src = frames[i]
            img.alpha_composite(im, (src[0] - x0, src[1] - y0))
        csrc = frames[charlie][1]
        if len(ids) == 1:   # the peck: Charlie is the left part of the pair
            cx = (img.width * 0.27)
        else:
            cx = (csrc[0] + csrc[2]) / 2 - x0
        comps.append((img, cx))
    half = max(max(cx, img.width - cx) for img, cx in comps)
    w = int(half * 2) + PAD * 2
    h = max(img.height for img, _ in comps) + PAD * 2
    out = Image.new("RGBA", (w * len(comps), h), (0, 0, 0, 0))
    for k, (img, cx) in enumerate(comps):
        out.alpha_composite(img, (k * w + int(w / 2 - cx), h - PAD - img.height))
    out.save(a.out)
    print("wrote", a.out, len(comps), "cells of", w, "x", h)


if __name__ == "__main__":
    main()
