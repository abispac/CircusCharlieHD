#!/usr/bin/env python3
"""Build assets/stage1-finish-rider-v3.png (Charlie cheering on the bowing lion).

    python3 tools/build_stage1_finish_v3.py --work DIR

DIR holds the import_sprites.py --chroma --rows 2 atlas (fin-atlas.png/json) of
art/source/incoming/stage1-finish-gemini-v1.jpeg.  Four cells of 512x521 like
v2 (drawFinishRider squeezes a cell into 134x141 units); one common scale so
the lion keeps its size from frame to frame, feet on row 516.
"""
import argparse, json, os
from PIL import Image

CW, CH, BOTTOM = 512, 521, 516


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/w")
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    atlas = Image.open(os.path.join(a.work, "fin-atlas.png")).convert("RGBA")
    cw, ch = json.load(open(os.path.join(a.work, "fin-atlas.json")))["cell"]
    cells = []
    for i in range(4):
        c = atlas.crop((i * cw, 0, (i + 1) * cw, ch))
        cells.append(c.crop(c.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()))
    s = min(min((CW - 4) / c.width for c in cells), (BOTTOM - 4) / max(c.height for c in cells))
    out = Image.new("RGBA", (CW * 4, CH), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        c = c.resize((round(c.width * s), round(c.height * s)), Image.LANCZOS)
        out.alpha_composite(c, (i * CW + (CW - c.width) // 2, BOTTOM - c.height))
    path = os.path.join(a.out, "stage1-finish-rider-v3.png")
    out.save(path)
    print("wrote", path, out.size, "scale", round(s, 3))


if __name__ == "__main__":
    main()
