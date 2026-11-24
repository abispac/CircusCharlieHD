#!/usr/bin/env python3
"""Build the Event 3 Charlie atlases (v5) in the cartoon base art.

    python3 tools/build_stage3_charlie_v5.py

Inputs are the single-row atlases that tools/import_sprites.py wrote for the
three source sheets (base pose sheet 2.png, the Gemini somersault sheet and
the Gemini struck/dizzy/cheer sheet).  Their path is given with --work DIR
(default /tmp/w, files base-atlas.png, somer-atlas.png, poses-atlas.png).

Writes
    assets/stage3-charlie-bounce-13-v5.png    (moving between drums)
    assets/stage3-charlie-vertical-7-v5.png   (bouncing in place)

Bounce cells: 0 crouch, 1 rise (fists), 2 arms up, 3-7 the five somersault
frames, 8 crouch, 9 dizzy sitting (fallen), 10 cheer arms out (also the
frozen frame), 11 cheer arms up, 12 surprised (struck).
Vertical cells: 0 crouch, 1 rise, 2 arms up, 3 star, 4 star, 5 rise, 6 arms up.
"""
import argparse
import os

from PIL import Image

PAD = 8
# Relative size of each source sheet so the head and body match the base art
# (the Gemini sheets draw Charlie a little smaller).
SCALE = {"base": 0.92, "somer": 1.0, "poses": 0.95}


def cells(path):
    im = Image.open(path).convert("RGBA")
    # every atlas is one row of equal cells; the count is implied by the aspect
    # of the cell, which the import wrote as height-tall cells of width cw
    return im


def split(im, count):
    cw = im.width // count
    return [im.crop((i * cw, 0, (i + 1) * cw, im.height)) for i in range(count)]


def clear_green(cell):
    # Pure green left between the legs of the base sheet (the old key colour).
    px = cell.load()
    for y in range(cell.height):
        for x in range(cell.width):
            r, g, b, a = px[x, y]
            if a and g > 190 and r < 90 and b < 90:
                px[x, y] = (r, g, b, 0)
    return cell


def trim(cell):
    box = cell.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    return cell.crop(box)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", default="/tmp/w")
    parser.add_argument("--out", default="assets")
    args = parser.parse_args()

    src = {}
    for name, count in (("base", 4), ("somer", 5), ("poses", 5)):
        sheet = Image.open(os.path.join(args.work, name + "-atlas.png")).convert("RGBA")
        frames = []
        for c in split(sheet, count):
            t = trim(clear_green(c) if name == "base" else c)
            s = SCALE[name]
            t = t.resize((max(1, round(t.width * s)), max(1, round(t.height * s))),
                         Image.LANCZOS)
            frames.append(t)
        src[name] = frames

    b, s, p = src["base"], src["somer"], src["poses"]
    bounce = [b[0], b[1], b[2], s[0], s[1], s[2], s[3], s[4], b[0], p[1], p[3],
              p[2], p[0]]
    vertical = [b[0], b[1], b[2], b[3], b[3], b[1], b[2]]

    def write(frames, name):
        cw = max(f.width for f in frames) + PAD * 2
        ch = max(f.height for f in frames) + PAD * 2
        atlas = Image.new("RGBA", (cw * len(frames), ch), (0, 0, 0, 0))
        for i, f in enumerate(frames):
            x = i * cw + (cw - f.width) // 2
            y = ch - PAD - f.height
            atlas.alpha_composite(f, (x, y))
        atlas.save(os.path.join(args.out, name))
        print("wrote", name, len(frames), "cells of", cw, "x", ch)

    write(bounce, "stage3-charlie-bounce-13-v5.png")
    write(vertical, "stage3-charlie-vertical-7-v5.png")


if __name__ == "__main__":
    main()
