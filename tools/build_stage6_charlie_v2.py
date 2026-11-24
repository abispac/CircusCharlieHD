#!/usr/bin/env python3
"""Build the Event 6 floor and tumble atlases in the cartoon Charlie.

    python3 tools/build_stage6_charlie_v2.py --work DIR

DIR holds poses-atlas.png, floor-atlas.png and somer-atlas.png (tools/
import_sprites.py --chroma output of the Gemini sheets in
art/source/incoming).  Writes
    assets/stage6-charlie-floor-7-v2.png   0 sitting dazed, 1 lying, 2 cheering,
                                           3 holding the bag, 4 waving, 5-6 walking
    assets/stage6-charlie-tumble-6-v2.png  six somersault cells (five drawn
                                           frames and the first again)
Everything is scaled by one factor so the cheering pose is about as tall as
the old painted one (SCALE).
"""
import argparse
import os

from PIL import Image

SCALE = 0.367
PAD = 8


def cells(path, count):
    im = Image.open(path).convert("RGBA")
    cw = im.width // count
    out = []
    for i in range(count):
        c = im.crop((i * cw, 0, (i + 1) * cw, im.height))
        c = c.crop(c.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
        out.append(c.resize((max(1, round(c.width * SCALE)), max(1, round(c.height * SCALE))),
                            Image.LANCZOS))
    return out


def write(frames, path):
    cw = max(f.width for f in frames) + PAD * 2
    ch = max(f.height for f in frames) + PAD * 2
    atlas = Image.new("RGBA", (cw * len(frames), ch), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        atlas.alpha_composite(f, (i * cw + (cw - f.width) // 2, ch - PAD - f.height))
    atlas.save(path)
    print("wrote", path, len(frames), "cells of", cw, "x", ch)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/w")
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    p = cells(os.path.join(a.work, "poses-atlas.png"), 5)
    f = cells(os.path.join(a.work, "floor-atlas.png"), 5)
    s = cells(os.path.join(a.work, "somer-atlas.png"), 5)
    write([p[1], f[0], p[2], f[1], f[2], f[3], f[4]],
          os.path.join(a.out, "stage6-charlie-floor-7-v2.png"))
    write([s[0], s[1], s[2], s[3], s[4], s[0]],
          os.path.join(a.out, "stage6-charlie-tumble-6-v2.png"))


if __name__ == "__main__":
    main()
