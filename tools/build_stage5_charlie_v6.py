#!/usr/bin/env python3
"""Stage 5 / 6 Charlie poses rebuilt from the approved Event 2 chubby Charlie.

    python3 tools/build_stage5_charlie_v6.py [--assets assets]

Writes
  stage5-charlie-jump-4-v6.png   take-off, rise (legs split), top (arms up), reach
  stage5-charlie-sit-1-v6.png    dazed on the grass (spiral eyes)
  stage6-charlie-tumble-6-v3.png the tucked Charlie turned through six steps
from assets/stage2-charlie-{jump-10,poses-4}-v5.png.
"""
import argparse, os
from PIL import Image

JUMP_PICK = [1, 3, 5, 2]      # take-off, rise, top, reach (indices in the 10-frame sheet)
TUMBLE_MAX = 170              # pixels across the tucked figure
SIT_H = 250                   # same height as the old sit cell


def split(path, n):
    im = Image.open(path).convert("RGBA")
    w = im.width // n
    out = []
    for i in range(n):
        c = im.crop((i * w, 0, (i + 1) * w, im.height))
        out.append(c.crop(c.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()))
    return out


def sheet(frames, pad=10):
    cw = max(f.width for f in frames) + 2 * pad
    ch = max(f.height for f in frames) + 2 * pad
    out = Image.new("RGBA", (cw * len(frames), ch), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * cw + (cw - f.width) // 2, ch - pad - f.height))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", default="assets")
    a = ap.parse_args()
    jump = split(os.path.join(a.assets, "stage2-charlie-jump-10-v5.png"), 10)
    poses = split(os.path.join(a.assets, "stage2-charlie-poses-4-v5.png"), 4)

    sheet([jump[i] for i in JUMP_PICK]).save(os.path.join(a.assets, "stage5-charlie-jump-4-v6.png"))

    sit = poses[2]
    s = SIT_H / sit.height
    sit = sit.resize((round(sit.width * s), SIT_H), Image.LANCZOS)
    sheet([sit], pad=8).save(os.path.join(a.assets, "stage5-charlie-sit-1-v6.png"))

    tuck = poses[3]
    s = TUMBLE_MAX / max(tuck.size)
    tuck = tuck.resize((round(tuck.width * s), round(tuck.height * s)), Image.LANCZOS)
    side = int((tuck.width ** 2 + tuck.height ** 2) ** 0.5) + 4
    frames = []
    for i in range(6):
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.alpha_composite(tuck, ((side - tuck.width) // 2, (side - tuck.height) // 2))
        r = canvas.rotate(-60 * i, resample=Image.BICUBIC)
        frames.append(r.crop(r.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()))
    # centre every turn on the same point so the spin does not wobble: same cell, centred
    cw = max(f.width for f in frames) + 12
    ch = max(f.height for f in frames) + 12
    out = Image.new("RGBA", (cw * 6, ch), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * cw + (cw - f.width) // 2, (ch - f.height) // 2))
    out.save(os.path.join(a.assets, "stage6-charlie-tumble-6-v3.png"))
    print("wrote v6 jump/sit and tumble v3")


if __name__ == "__main__":
    main()
