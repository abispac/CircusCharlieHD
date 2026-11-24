#!/usr/bin/env python3
"""Build assets/stage1-burn-rider-v2.png: the burning lion and rider.

    python3 tools/build_stage1_burn_v2.py

The v1 strip was four flame-textured silhouettes.  This one burns the new
cartoon lion and Charlie: the run frames (A, B, C, B) are recoloured with a
fire ramp and given flame tongues rising off the silhouette, four cells of
512x407 like v1 (feet at BOTTOM; see kFrameBottoms in drawBurningRider).
"""
import numpy as np
from PIL import Image, ImageFilter

CELL_W, CELL_H, BOTTOM = 512, 407, 395
FIGURE_W = 430


def ramp(t):
    t = np.clip(t, 0, 1)[..., None]
    c0 = np.array([150, 15, 0.0]); c1 = np.array([240, 70, 0.0])
    c2 = np.array([255, 160, 10.0]); c3 = np.array([255, 235, 120.0])
    out = np.where(t < 0.4, c0 + (c1 - c0) * (t / 0.4),
          np.where(t < 0.75, c1 + (c2 - c1) * ((t - 0.4) / 0.35),
                   c2 + (c3 - c2) * ((t - 0.75) / 0.25)))
    return out


def burn_cell(src, seed):
    rng = np.random.default_rng(seed)
    bb = src.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    fig = src.crop(bb)
    s = FIGURE_W / fig.width
    fig = fig.resize((FIGURE_W, round(fig.height * s)), Image.LANCZOS)
    canvas = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    ox = (CELL_W - fig.width) // 2
    oy = BOTTOM - fig.height
    a = np.zeros((CELL_H, CELL_W), np.float32)
    rgb = np.array(fig.convert("RGB")).astype(np.float32)
    al = np.array(fig.getchannel("A")).astype(np.float32) / 255
    lum = (0.3 * rgb[..., 0] + 0.59 * rgb[..., 1] + 0.11 * rgb[..., 2]) / 255
    body = ramp(0.25 + 0.75 * lum)
    layer = np.zeros((CELL_H, CELL_W, 4), np.float32)
    h, w = al.shape
    layer[oy:oy + h, ox:ox + w, :3] = body
    layer[oy:oy + h, ox:ox + w, 3] = al
    a[oy:oy + h, ox:ox + w] = al
    # flame tongues: the silhouette smeared upward with noisy columns
    tongue = np.zeros_like(a)
    for k in range(1, 9):
        shift = k * 7
        noise = rng.normal(0, 3.0)
        dx = int(noise)
        sh = np.roll(np.roll(a, -shift, axis=0), dx, axis=1)
        sh[CELL_H - shift:, :] = 0
        tongue = np.maximum(tongue, sh * (1 - k / 9.0))
    tongue_img = Image.fromarray((tongue * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))
    t = np.array(tongue_img).astype(np.float32) / 255
    mask = (rng.random((CELL_H // 6, CELL_W // 6)) * 0.9 + 0.35)
    mask = np.array(Image.fromarray((mask * 255).astype(np.uint8)).resize(
        (CELL_W, CELL_H), Image.BICUBIC)).astype(np.float32) / 255
    flame = np.clip((t * 1.6 - (1 - mask) * 0.55), 0, 1)
    fcol = ramp(0.35 + flame * 0.65)
    out = np.zeros((CELL_H, CELL_W, 4), np.float32)
    fa = flame * (1 - layer[..., 3])
    out[..., :3] = fcol * fa[..., None] + layer[..., :3] * layer[..., 3:4]
    out[..., 3] = np.clip(fa + layer[..., 3], 0, 1)
    nz = out[..., 3] > 0
    out[..., :3][nz] /= out[..., 3][nz][:, None]
    out[..., 3] *= 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def main():
    frames = []
    for i, n in enumerate(["run-a", "run-b", "run-c", "run-b"]):
        frames.append(burn_cell(Image.open("assets/stage1-rider-%s-v3.png" % n).convert("RGBA"), 11 + i))
    strip = Image.new("RGBA", (CELL_W * 4, CELL_H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        strip.alpha_composite(f, (i * CELL_W, 0))
    strip.save("assets/stage1-burn-rider-v2.png")
    print("wrote assets/stage1-burn-rider-v2.png")


if __name__ == "__main__":
    main()
