#!/usr/bin/env python3
"""Build the Event 1 lion-and-rider canvases (v3, cartoon Charlie and lion).

    python3 tools/build_stage1_riders_v3.py --work DIR

DIR holds s1-atlas.png / s1-atlas.json, tools/import_sprites.py --chroma
--rows 2 output for art/source/incoming/stage1-riders-gemini-v1.jpeg (five
frames: run A, B, C, backing E, F).  Each frame goes on a 1536x1024 canvas
like the v2 files, scaled to the old frame's width and placed at the old
frame's bottom and centre, so the game's anchor logic is unchanged.
Writes assets/stage1-rider-{run-a,run-b,run-c,back-e,back-f}-v3.png
"""
import argparse
import json
import os

from PIL import Image

OLD = {  # name -> (width, bottom, centre x) of the v2 frame as the game drew it (after its size correction)
    "run-a": (1066, 824, 730.6),
    "run-b": (1062, 843, 732.0),
    "run-c": (1102, 783, 701.0),
    "back-e": (1004, 840, 811.1),
    "back-f": (975, 840, 819.8)}
ORDER = ["run-a", "run-b", "run-c", "back-e", "back-f"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/w")
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    atlas = Image.open(os.path.join(a.work, "s1-atlas.png")).convert("RGBA")
    meta = json.load(open(os.path.join(a.work, "s1-atlas.json")))
    cw, ch = meta["cell"]
    cells = []
    for i in range(len(ORDER)):
        c = atlas.crop((i * cw, 0, (i + 1) * cw, ch))
        cells.append(c.crop(c.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()))
    # one scale for every frame (they come from one sheet), taken from the run frames
    s = sum(OLD[n][0] / cells[i].width for i, n in enumerate(ORDER[:3])) / 3
    for i, name in enumerate(ORDER):
        cell = cells[i]
        _, bottom, cx = OLD[name]
        w = round(cell.width * s)
        cell = cell.resize((w, round(cell.height * s)), Image.LANCZOS)
        canvas = Image.new("RGBA", (1536, 1024), (0, 0, 0, 0))
        canvas.alpha_composite(cell, (round(cx - w / 2), bottom - cell.height))
        path = os.path.join(a.out, "stage1-rider-%s-v3.png" % name)
        canvas.save(path)
        print("wrote", path, cell.size)


if __name__ == "__main__":
    main()
