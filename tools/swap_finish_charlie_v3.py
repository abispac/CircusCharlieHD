#!/usr/bin/env python3
"""Replace the rider in the Gemini finish frames with the chubby Event 2 Charlie.

    python3 tools/swap_finish_charlie_v3.py --work DIR

Reads DIR/fin-atlas.png/json (import of stage1-finish-gemini-v1.jpeg) and the
Event 2 atlases assets/stage2-charlie-{walk-9,jump-10}-v5.png.  Clears the old
rider's pixels above the saddle (anything that is not lion/saddle coloured),
stands the chubby Charlie on the saddle and writes DIR/fin2-atlas.png/json for
tools/build_stage1_finish_v3.py --atlas fin2.
"""
import argparse, colorsys, json, os, shutil
import numpy as np
from PIL import Image

PICK = [("walk", 4), ("jump", 3), ("jump", 6), ("jump", 4)]
CHARLIE_H = 214  # old rider height in the cell (hat top to shoe soles)


def split(path, n):
    im = Image.open(path).convert("RGBA")
    w = im.width // n
    out = []
    for i in range(n):
        c = im.crop((i * w, 0, (i + 1) * w, im.height))
        out.append(c.crop(c.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()))
    return out


def lion_colour(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h *= 360
    if (h >= 335 or h <= 14) and s > 0.45:
        return True                                   # red saddle
    if 14 < h <= 62 and v > 0.18 and not (h < 30 and s > 0.85 and v > 0.85):
        return True                                   # fur, trim, star, brown belt (not the orange overalls)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/w")
    ap.add_argument("--assets", default="assets")
    a = ap.parse_args()
    atlas = Image.open(os.path.join(a.work, "fin-atlas.png")).convert("RGBA")
    cw, ch = json.load(open(os.path.join(a.work, "fin-atlas.json")))["cell"]
    walk = split(os.path.join(a.assets, "stage2-charlie-walk-9-v5.png"), 9)
    jump = split(os.path.join(a.assets, "stage2-charlie-jump-10-v5.png"), 10)
    src = {"walk": walk, "jump": jump}
    out = Image.new("RGBA", atlas.size, (0, 0, 0, 0))
    for i, (kind, idx) in enumerate(PICK):
        cell = atlas.crop((i * cw, 0, (i + 1) * cw, ch))
        px = np.array(cell)
        # old shoes: purple/green pixels in the upper part give the stand point
        purple = (px[..., 0] > 90) & (px[..., 2] > 120) & (px[..., 1] < 90) & (px[..., 3] > 128)
        ys, xs = np.where(purple & (np.arange(ch)[:, None] < 250))
        cx, foot = int(xs.mean()), int(ys.max()) + 6
        # above the footprint of the old shoes: everything that is not lion goes
        top = foot - 44
        for y in range(0, min(foot + 8, ch)):
            for x in range(cw):
                if px[y, x, 3] <= 8:
                    continue
                inside = y >= top and abs(x - cx) <= 58
                if y < 203:
                    px[y, x, 3] = 0
                elif inside and not lion_colour(*px[y, x, :3]):
                    px[y, x, 3] = 0
        cell = Image.fromarray(px)
        c = src[kind][idx]
        s = CHARLIE_H / c.height
        c = c.resize((round(c.width * s), round(c.height * s)), Image.LANCZOS)
        cell.alpha_composite(c, (cx - c.width // 2, foot - c.height))
        out.alpha_composite(cell, (i * cw, 0))
    out.save(os.path.join(a.work, "fin2-atlas.png"))
    shutil.copy(os.path.join(a.work, "fin-atlas.json"), os.path.join(a.work, "fin2-atlas.json"))
    print("wrote fin2-atlas.png")


if __name__ == "__main__":
    main()
