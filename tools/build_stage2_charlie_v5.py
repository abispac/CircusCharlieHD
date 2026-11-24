#!/usr/bin/env python3
"""Build the Event 2 (tightrope) Charlie atlases (v5) in the cartoon base art.

    python3 tools/build_stage2_charlie_v5.py --work DIR

DIR holds the tools/import_sprites.py --chroma atlases (+json) of the Gemini
sheets in art/source/incoming:
    walk-atlas.png   stage2-charlie-walk-gemini-v1.jpeg    (--rows 3, 9 frames)
    jump-atlas.png   stage2-charlie-jump-gemini-v1.jpeg    (--rows 2, 10 frames)
    ft-atlas.png     stage2-charlie-fallen-tuck-gemini-v2.jpeg (--rows 1, 2 frames)
Writes assets/stage2-charlie-{walk-9,jump-10,poses-4}-v5.png.
poses-4: 0 stand (arms out), 1 cheer (arms up), 2 fallen (dizzy), 3 tuck.
Each source frame is trimmed and stood on a common baseline; FT_SCALE brings
the fallen/tuck sheet to the scale of the other two.
"""
import argparse, os
from PIL import Image

PAD = 8
FT_SCALE = 0.55


def split(path, n):
    im = Image.open(path).convert("RGBA")
    cw = im.width // n
    out = []
    for i in range(n):
        c = im.crop((i * cw, 0, (i + 1) * cw, im.height))
        out.append(c.crop(c.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()))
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
    ap.add_argument("--work", default="/tmp/w2")
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    walk = split(os.path.join(a.work, "walk-atlas.png"), 9)
    jump = split(os.path.join(a.work, "jump-atlas.png"), 10)
    ft = split(os.path.join(a.work, "ft-atlas.png"), 2)
    ft = [f.resize((round(f.width * FT_SCALE), round(f.height * FT_SCALE)), Image.LANCZOS) for f in ft]
    write(walk, os.path.join(a.out, "stage2-charlie-walk-9-v5.png"))
    write(jump, os.path.join(a.out, "stage2-charlie-jump-10-v5.png"))
    write([walk[4], jump[6], ft[0], ft[1]], os.path.join(a.out, "stage2-charlie-poses-4-v5.png"))


if __name__ == "__main__":
    main()
