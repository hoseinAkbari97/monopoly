"""paper_style/paper_assets.py

Procedural assets for the paper-cutout (collage) look inspired by sample2.jpg:
  * wood_bg_{w}x{h}.png    - painted sky-blue wooden board backdrop
  * paper_tex_{w}x{h}.png  - warm paper/fabric fibre texture (multiply overlay)

Everything is generated from a fixed seed so renders are reproducible.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def _aniso_noise(rng, w, h, gx, gy):
    """Smooth anisotropic noise in [-1, 1] (gx x gy random grid, bicubic)."""
    gx = max(2, int(gx))
    gy = max(2, int(gy))
    a = rng.standard_normal((gy, gx)).astype(np.float32)
    a -= a.min()
    a = a / (np.ptp(a) + 1e-6) * 255.0
    im = Image.fromarray(a.astype(np.uint8))
    im = im.resize((w, h), Image.BICUBIC)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr -= arr.mean()
    return arr


def make_wood_background(w, h, seed=20261226):
    """Painted sky-blue wooden board, like the backdrop in sample2.jpg."""
    rng = np.random.default_rng(seed)
    base = np.array([63.0, 151.0, 211.0], dtype=np.float32)  # #3F97D3

    # large soft paint/wood variation
    low = _aniso_noise(rng, w, h, 5, 4) * 0.05
    # vertical wood grain (narrow streaks, long along y)
    grain_v = _aniso_noise(rng, w, h, max(24, w // 26), max(3, h // 420)) * 0.055
    # fine vertical streaks
    grain_v2 = _aniso_noise(rng, w, h, max(48, w // 10), max(4, h // 260)) * 0.025
    # horizontal wavy bands (painted wood)
    grain_h = _aniso_noise(rng, w, h, 4, max(20, h // 16)) * 0.035

    shade = 1.0 + low + grain_v + grain_v2 + grain_h

    # subtle horizontal plank seams
    seams = np.zeros((h, w), dtype=np.float32)
    n_planks = 5
    for i in range(1, n_planks):
        y = int(h * i / n_planks + rng.integers(-int(h * 0.02), int(h * 0.02)))
        seams[max(0, y - 1):y + 2, :] -= 0.045
        seams[min(h - 1, y + 2):min(h, y + 5), :] += 0.025

    img = base[None, None, :] * (shade + seams)[:, :, None]

    # ---- painted brush strokes (thin, low-contrast) ----
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    dr = ImageDraw.Draw(layer)
    n_strokes = max(250, (w * h) // 9000)
    for _ in range(n_strokes):
        x0 = rng.uniform(-0.1 * w, 1.05 * w)
        y0 = rng.uniform(0, h)
        length = rng.uniform(0.04, 0.22) * h
        ang = rng.normal(0.0, 0.06)
        x1 = x0 + np.sin(ang) * length
        y1 = y0 + length
        bright = rng.choice([-1.0, 1.0]) * rng.uniform(0.4, 1.0)
        if bright > 0:
            col = (int(40 * bright), int(45 * bright), int(50 * bright))
        else:
            col = (int(30 * -bright), int(35 * -bright), int(42 * -bright))
        dr.line([x0, y0, x1, y1], fill=col, width=int(rng.integers(2, 7)))
    layer = layer.filter(ImageFilter.GaussianBlur(max(1.0, w / 1600)))
    strokes = np.asarray(layer, dtype=np.float32) / 255.0
    img += strokes * 55.0

    # fine canvas/wood grain
    fine = rng.normal(0.0, 0.013, (h, w)).astype(np.float32)
    img *= (1.0 + fine)[:, :, None]

    # gentle vignette (keeps focus in the centre)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.5) * 2.0
    r2 = nx * nx + ny * ny
    vig = 1.0 - 0.13 * np.clip(r2 - 0.35, 0.0, 1.0)
    img *= vig[:, :, None]

    img = np.clip(img, 0, 255).astype(np.uint8)
    out = ASSETS_DIR / f"wood_bg_{w}x{h}.png"
    Image.fromarray(img, "RGB").save(out, optimize=True)
    return out


def make_paper_texture(w, h, seed=20261227):
    """Warm paper / felt fibre texture that is multiplied over the frame.

    Mean brightness stays near white (~0.93) so colours remain vivid while
    every flat shape picks up paper fibre, pulp blotches and a fine weave.
    """
    rng = np.random.default_rng(seed)

    blotch = _aniso_noise(rng, w, h, max(8, w // 120), max(8, h // 120)) * 0.085
    blotch2 = _aniso_noise(rng, w, h, max(24, w // 28), max(24, h // 28)) * 0.048

    # fine woven/felt crosshatch
    period = max(3.5, w / 760.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weave = (np.sin(xx * 2 * np.pi / period) * np.sin(yy * 2 * np.pi / period)) * 0.030

    # paper fibres: short light and dark strokes
    layer = Image.new("L", (w, h), 128)
    dr = ImageDraw.Draw(layer)
    n_fib = max(900, (w * h) // 4200)
    for _ in range(n_fib):
        x0 = rng.uniform(0, w)
        y0 = rng.uniform(0, h)
        ang = rng.uniform(0, np.pi)
        length = rng.uniform(0.004, 0.028) * w
        x1 = x0 + np.cos(ang) * length
        y1 = y0 + np.sin(ang) * length
        if rng.random() < 0.55:
            v = int(rng.integers(96, 118))
        else:
            v = int(rng.integers(140, 170))
        dr.line([x0, y0, x1, y1], fill=v, width=int(rng.integers(1, 3)))
    layer = layer.filter(ImageFilter.GaussianBlur(max(0.6, w / 4000)))
    fib = (np.asarray(layer, dtype=np.float32) - 128.0) / 128.0 * 0.115

    grain = rng.normal(0.0, 0.022, (h, w)).astype(np.float32)

    lum = 1.0 + blotch + blotch2 + weave + fib + grain
    # warm paper tint: slightly less blue
    r = np.clip(lum * 252.0, 195, 255)
    g = np.clip(lum * 246.0, 190, 255)
    b = np.clip(lum * 234.0, 178, 255)
    img = np.stack([r, g, b], axis=-1).astype(np.uint8)
    out = ASSETS_DIR / f"paper_tex_{w}x{h}.png"
    Image.fromarray(img, "RGB").save(out, optimize=True)
    return out


def ensure_assets(w, h, force=False):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    bg = ASSETS_DIR / f"wood_bg_{w}x{h}.png"
    tex = ASSETS_DIR / f"paper_tex_{w}x{h}.png"
    if force or not bg.exists():
        make_wood_background(w, h)
    if force or not tex.exists():
        make_paper_texture(w, h)
    return bg, tex


if __name__ == "__main__":
    import sys
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 3840
    H = int(sys.argv[2]) if len(sys.argv) > 2 else 2160
    bg, tex = ensure_assets(W, H, force=True)
    print("wood background:", bg)
    print("paper texture :", tex)
