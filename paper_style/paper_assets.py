"""paper_style/paper_assets.py

Procedural assets for the flat paper-cutout backdrop:

  * wood_bg_{w}x{h}.png    - warm cream paper sheet (like the reference
                             character sheet: soft off-white with very light
                             mottle and paper fibre)
  * paper_tex_{w}x{h}.png  - light paper fibre texture (subtle multiply overlay)

Everything is generated from a fixed seed so renders are reproducible.
"""

import numpy as np
from PIL import Image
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


def make_paper_background(w, h, seed=20261227):
    """Warm cream paper sheet, close to the reference sheet backdrop."""
    rng = np.random.default_rng(seed)
    k = w / 1920.0
    base = np.array([245.0, 237.0, 217.0], dtype=np.float32)  # #F5EDD9

    # soft mottle + fibre, all very low contrast so the flat look stays clean
    mottle = _noise_rect(rng, w, h, 180 * k, 180 * k) * 0.012
    cloud = _noise_rect(rng, w, h, 60 * k, 34 * k) * 0.008
    fibre = _noise_rect(rng, w, h, 9 * k, 1.3 * k) * 0.008
    tooth = rng.normal(0.0, 0.004, (h, w)).astype(np.float32)

    lum = 1.0 + mottle + cloud + fibre + tooth

    # very light warm paper edge (centre stays clean)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.5) * 2.0
    r2 = nx * nx + ny * ny
    lum *= 1.0 - 0.020 * np.clip(r2 - 0.45, 0.0, 1.0)

    img = np.clip(base[None, None, :] * lum[:, :, None], 0, 255).astype(np.uint8)
    out = ASSETS_DIR / f"wood_bg_{w}x{h}.png"
    Image.fromarray(img, "RGB").save(out, optimize=True)
    return out


def make_paper_texture(w, h, seed=20261228):
    """Light paper grain overlay (mean ~0.985) used very subtly when compositing."""
    rng = np.random.default_rng(seed)
    k = w / 1920.0
    blotch = _noise_rect(rng, w, h, 70 * k, 70 * k) * 0.018
    fibre = _noise_rect(rng, w, h, 6 * k, 1.1 * k) * 0.014
    grain = rng.normal(0.0, 0.008, (h, w)).astype(np.float32)

    lum = 0.985 + blotch + fibre + grain
    r = np.clip(lum * 255.0, 210, 255)
    g = np.clip(lum * 250.0, 205, 255)
    b = np.clip(lum * 238.0, 195, 255)
    img = np.stack([r, g, b], axis=-1).astype(np.uint8)
    out = ASSETS_DIR / f"paper_tex_{w}x{h}.png"
    Image.fromarray(img, "RGB").save(out, optimize=True)
    return out


def ensure_assets(w, h, force=False):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    bg = ASSETS_DIR / f"wood_bg_{w}x{h}.png"
    tex = ASSETS_DIR / f"paper_tex_{w}x{h}.png"
    if force or not bg.exists():
        make_paper_background(w, h)
    if force or not tex.exists():
        make_paper_texture(w, h)
    return bg, tex


if __name__ == "__main__":
    import sys
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 2560
    H = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
    bg, tex = ensure_assets(W, H, force=True)
    print("paper background:", bg)
    print("paper texture   :", tex)
