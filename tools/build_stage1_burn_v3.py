#!/usr/bin/env python3
"""Build assets/stage1-burn-rider-v3.png from the Gemini burnt sheet.

    python3 tools/build_stage1_burn_v3.py --work DIR

DIR holds tools/import_sprites.py --chroma --rows 2 output (burn-atlas.png/json)
for art/source/incoming/stage1-burn-gemini-v2.jpeg (four scorched frames).
Writes four cells of 512x407, feet on row BOTTOM, each frame scaled to the
width of the matching running frame as the game draws it (see
kFrameBottoms / kBurnWidth in drawBurningRider).
"""
import argparse, json, os
from PIL import Image

CELL_W, CELL_H, BOTTOM = 512, 407, 395
# figure width in cell pixels: the running frames are ~99-105 world units wide
# and the cell is drawn 148 units for 512 px
WIDTHS = [350, 364, 350, 364]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/w")
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    atlas = Image.open(os.path.join(a.work, "burn-atlas.png")).convert("RGBA")
    cw, ch = json.load(open(os.path.join(a.work, "burn-atlas.json")))["cell"]
    out = Image.new("RGBA", (CELL_W * 4, CELL_H), (0, 0, 0, 0))
    for i in range(4):
        c = atlas.crop((i * cw, 0, (i + 1) * cw, ch))
        c = c.crop(c.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
        s = WIDTHS[i] / c.width
        c = c.resize((WIDTHS[i], round(c.height * s)), Image.LANCZOS)
        out.alpha_composite(c, (i * CELL_W + (CELL_W - c.width) // 2, BOTTOM - c.height))
    path = os.path.join(a.out, "stage1-burn-rider-v3.png")
    out.save(path)
    print("wrote", path, out.size)


if __name__ == "__main__":
    main()
