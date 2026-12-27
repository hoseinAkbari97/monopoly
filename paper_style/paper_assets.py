"""paper_style/paper_assets.py

Procedural assets for the paper-collage backdrop:

  * wood_bg_{w}x{h}.png    - painted sky-blue wooden board (like sample2.jpg:
                             bright sky-blue paint with fine horizontal grain
                             and soft brushed variation)
  * paper_tex_{w}x{h}.png  - light paper fibre texture (subtle multiply overlay)

Everything is generated from a fixed seed so renders are reproducible.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def _noise_rect(rng, w, h, sx, sy):
    """Seamless gaussian noise (unit std) on a w x h rectangle. sx/sy in px."""
    white = rng.standard_normal((h, w)).astype(np.float32)
    F = np.fft.rfft2(white)
    fy = np.fft.fftfreq(h)[:, None].astype(np.float32)
    fx = np.fft.rfftfreq(w)[None, :].astype(np.float32)
    filt = np.exp(-2.0 * (np.pi ** 2) * ((fx * sx) ** 2 + (fy * sy) ** 2))
    out = np.fft.irfft2(F * filt, s=(h, w)).astype(np.float32)
    out -= out.mean()
    out /= (out.std() + 1e-6)
    return out


def make_wood_background(w, h, seed=20261226):
    """Bright sky-blue painted wooden board, close to the sample backdrop."""
    rng = np.random.default_rng(seed)
    k = w / 1920.0
    base = np.array([65.5, 158.0, 228.0], dtype=np.float32)  # #419EE4

    # broad painted variation + horizontal wood grain (long in x, thin in y)
    broad = _noise_rect(rng, w, h, 170 * k, 34 * k) * 0.016
    bands = _noise_rect(rng, w, h, 260 * k, 9 * k) * 0.016
    grain = _noise_rect(rng, w, h, 110 * k, 2.2 * k) * 0.016
    fine = _noise_rect(rng, w, h, 36 * k, 1.1 * k) * 0.010
    soft = _noise_rect(rng, w, h, 40 * k, 18 * k) * 0.010

    lum = 1.0 + broad + bands + grain + fine + soft

    # faint speckle and paint tooth
    tooth = rng.normal(0.0, 0.006, (h, w)).astype(np.float32)
    lum += tooth

    # gentle edge shade (keeps the centre bright, barely noticeable)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.5) * 2.0
    r2 = nx * nx + ny * ny
    lum *= 1.0 - 0.035 * np.clip(r2 - 0.4, 0.0, 1.0)

    img = np.clip(base[None, None, :] * lum[:, :, None], 0, 255).astype(np.uint8)
    out = ASSETS_DIR / f"wood_bg_{w}x{h}.png"
    Image.fromarray(img, "RGB").save(out, optimize=True)
    return out


def make_paper_texture(w, h, seed=20261227):
    """Light paper grain overlay (mean ~0.97) used very subtly when compositing."""
    rng = np.random.default_rng(seed)
    k = w / 1920.0
    blotch = _noise_rect(rng, w, h, 60 * k, 60 * k) * 0.030
    fibre = _noise_rect(rng, w, h, 1.1 * k, 0.9 * k) * 0.020
    grain = rng.normal(0.0, 0.010, (h, w)).astype(np.float32)

    lum = 0.97 + blotch + fibre + grain
    r = np.clip(lum * 252.0, 200, 255)
    g = np.clip(lum * 246.0, 195, 255)
    b = np.clip(lum * 232.0, 182, 255)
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
