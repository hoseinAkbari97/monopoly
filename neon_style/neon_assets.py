"""neon_style/neon_assets.py

Procedural assets for the dark neon vector backdrop:

  * neon_bg_{w}x{h}.png   - deep navy gradient, soft cyan / magenta haze,
                            faint wall grid, perspective floor grid and a
                            glowing cyan horizon line at world y = -2.95
                            (the same floor seam used by all scenes)
  * vignette_{w}x{h}.png  - soft dark corner vignette (RGBA, transparent centre)

World mapping: x in [-7.111, 7.111], y in [-4, 4], centre at (0, 0).
"""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

FRAME_W = 14.2222
FRAME_H = 8.0
SEAM_Y = -2.95


def _smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _glow(wx, wy, cx, cy, rx, ry):
    return np.exp(-(((wx - cx) / rx) ** 2 + ((wy - cy) / ry) ** 2))


def make_neon_background(w, h, seed=20261227):
    rng = np.random.default_rng(seed)
    k = w / 1920.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wx = (xx + 0.5) / w * FRAME_W - FRAME_W / 2.0
    wy = FRAME_H / 2.0 - (yy + 0.5) / h * FRAME_H

    # ---- base vertical gradient: near-black indigo ----
    top = np.array([4.0, 5.0, 14.0], dtype=np.float32)
    mid = np.array([11.0, 13.0, 36.0], dtype=np.float32)
    bot = np.array([5.0, 6.0, 17.0], dtype=np.float32)
    ty = np.clip((wy + 4.0) / 8.0, 0.0, 1.0)          # 0 bottom -> 1 top
    img = np.empty((h, w, 3), dtype=np.float32)
    lower = ty < 0.45
    t_lo = np.clip(ty / 0.45, 0.0, 1.0)[:, :, None]
    t_hi = np.clip((ty - 0.45) / 0.55, 0.0, 1.0)[:, :, None]
    img = np.where(lower[:, :, None],
                   bot[None, None, :] + (mid - bot)[None, None, :] * t_lo,
                   mid[None, None, :] + (top - mid)[None, None, :] * t_hi)

    # ---- coloured haze pools ----
    g_cyan = _glow(wx, wy, -5.2, 1.8, 4.0, 3.0)
    g_mag = _glow(wx, wy, 5.4, -1.2, 3.8, 3.2)
    g_violet = _glow(wx, wy, 0.0, 1.0, 4.6, 3.0)
    img += g_cyan[:, :, None] * np.array([0.0, 34.0, 52.0], dtype=np.float32)
    img += g_mag[:, :, None] * np.array([55.0, 6.0, 48.0], dtype=np.float32)
    img += g_violet[:, :, None] * np.array([24.0, 14.0, 54.0], dtype=np.float32)

    # ---- faint wall grid (upper area) ----
    wall_mask = _smoothstep(SEAM_Y - 0.02, SEAM_Y + 0.10, wy)
    gx = np.abs(((wx + 0.5) % 1.0) - 0.5)
    gy = np.abs(((wy + 0.5) % 1.0) - 0.5)
    line = np.exp(-(gx / 0.010) ** 2) + np.exp(-(gy / 0.010) ** 2)
    wall_grid = np.clip(line, 0.0, 1.0) * wall_mask
    img += wall_grid[:, :, None] * np.array([10.0, 24.0, 44.0], dtype=np.float32)
    # a few brighter cross marks at grid intersections
    cross = np.exp(-(gx / 0.022) ** 2) * np.exp(-(gy / 0.022) ** 2) * wall_mask
    img += cross[:, :, None] * np.array([20.0, 64.0, 96.0], dtype=np.float32)

    # ---- floor: darker with cyan/magenta wash ----
    floor_mask = (wy < SEAM_Y).astype(np.float32)
    fy = np.clip((SEAM_Y - wy) / (FRAME_H / 2.0 - SEAM_Y), 0.0, 1.0)
    floor_col = np.empty((h, w, 3), dtype=np.float32)
    f_far = np.array([7.0, 9.0, 27.0], dtype=np.float32)
    f_near = np.array([2.0, 3.0, 10.0], dtype=np.float32)
    floor_col = f_far[None, None, :] + (f_near - f_far)[None, None, :] * (fy[:, :, None] ** 0.7)
    img = img * (1.0 - floor_mask[:, :, None]) + floor_col * floor_mask[:, :, None]

    # ---- perspective floor grid (drawn as a transparent overlay) ----
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)

    def px(x):
        return (x + FRAME_W / 2.0) / FRAME_W * w

    def py(y):
        return (FRAME_H / 2.0 - y) / FRAME_H * h

    vpx, vpy = 0.0, -1.35
    lw = max(1, int(round(1.8 * k)))
    # radiating lines from the vanishing point through the floor
    for i in range(-18, 19):
        bx = i * 0.82
        t0 = (vpy - SEAM_Y) / (vpy - (-4.6))
        sx = vpx + (bx - vpx) * t0
        # colour fades cyan (left) to magenta (right)
        u = max(0.0, min(1.0, (i + 18) / 36.0))
        col = (int(0 + 150 * u), int(150 - 90 * u), int(220 - 40 * u), 92)
        dr.line([px(sx), py(SEAM_Y), px(bx), py(-4.08)], fill=col, width=lw)
    # cross lines, closer together near the horizon
    for j in range(10):
        yy_w = SEAM_Y - 0.13 * (1.42 ** j) * 0.55
        if yy_w < -3.98:
            break
        dr.line([0, py(yy_w), w, py(yy_w)], fill=(86, 178, 236, 60), width=max(1, lw - 1))
    # horizontal accent under the seam (cyan -> magenta gradient made of segments)
    for seg in range(40):
        x0 = -7.2 + seg * 0.36
        x1 = x0 + 0.36
        u = seg / 39.0
        col = (int(30 + 205 * u), int(220 - 160 * u), int(255 - 25 * u), 205)
        dr.line([px(x0), py(SEAM_Y), px(x1), py(SEAM_Y)], fill=col, width=max(2, int(round(3.2 * k))))

    lay_soft = lay.filter(ImageFilter.GaussianBlur(radius=max(0.8, 1.2 * k)))
    lay_tight = lay.filter(ImageFilter.GaussianBlur(radius=max(2.0, 3.0 * k)))
    pil = Image.alpha_composite(pil, lay_tight)
    pil = Image.alpha_composite(pil, lay_soft)

    # ---- horizon glow band at the wall/floor seam ----
    arr = np.asarray(pil.convert("RGB"), dtype=np.float32).copy()
    seam = np.exp(-((wy - SEAM_Y) / 0.055) ** 2)
    arr += seam[:, :, None] * np.array([28.0, 120.0, 170.0], dtype=np.float32)
    seam_wide = np.exp(-((wy - SEAM_Y) / 0.22) ** 2)
    arr += seam_wide[:, :, None] * np.array([8.0, 26.0, 44.0], dtype=np.float32)
    # fine grain to avoid banding in the dark gradients
    grain = rng.normal(0.0, 0.8, (h, w, 1)).astype(np.float32)
    arr = np.clip(arr + grain, 0, 255).astype(np.uint8)

    out_img = Image.fromarray(arr, "RGB")
    out = ASSETS_DIR / f"neon_bg_{w}x{h}.png"
    out_img.save(out, optimize=True)
    return out


def make_vignette(w, h):
    """Soft dark corner vignette as RGBA (transparent centre)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.5) * 2.0
    r = np.sqrt((nx * 0.94) ** 2 + (ny * 1.02) ** 2)
    a = _smoothstep(0.66, 1.46, r) * 0.56
    alpha = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = 2
    rgba[:, :, 1] = 3
    rgba[:, :, 2] = 10
    rgba[:, :, 3] = alpha
    img = Image.fromarray(rgba, "RGBA")
    out = ASSETS_DIR / f"vignette_{w}x{h}.png"
    img.save(out, optimize=True)
    return out


def ensure_assets(w, h, force=False):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    bg = ASSETS_DIR / f"neon_bg_{w}x{h}.png"
    vig = ASSETS_DIR / f"vignette_{w}x{h}.png"
    if force or not bg.exists():
        make_neon_background(w, h)
    if force or not vig.exists():
        make_vignette(w, h)
    return bg, vig


if __name__ == "__main__":
    import sys

    W = int(sys.argv[1]) if len(sys.argv) > 1 else 2560
    H = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
    bg, vig = ensure_assets(W, H, force=True)
    print("neon backdrop:", bg)
    print("vignette     :", vig)
