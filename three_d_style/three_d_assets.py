"""three_d_style/three_d_assets.py

Procedural assets for the 3D-look backdrop:

  * room_bg_{w}x{h}.png    - lit 3D studio room: warm sunlit plaster wall with
                             a soft key light, dado rail, wooden baseboard and
                             a polished wooden floor in perspective (the floor
                             seam sits at world y = -2.95, same as the scenes)
  * vignette_{w}x{h}.png   - soft RGBA corner vignette (dark cinematic falloff)

Everything is generated from a fixed seed so renders are reproducible.
World mapping: x in [-7.111, 7.111], y in [-4, 4], centre at (0, 0).
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS_DIR = __import__("pathlib").Path(__file__).resolve().parent / "assets"

FRAME_W = 14.2222
FRAME_H = 8.0
SEAM_Y = -2.95          # wall / floor seam in world coords


def _smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _noise(rng, shape, scale, amp):
    """Cheap smooth noise: low-res random field upsampled bilinearly."""
    h, w = shape
    sh = max(2, int(h / scale) + 2)
    sw = max(2, int(w / scale) + 2)
    small = rng.standard_normal((sh, sw)).astype(np.float32)
    img = Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-6) * 255).astype(np.uint8))
    img = img.resize((w, h), Image.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0 - 0.5
    return arr * amp


def make_room_background(w, h, seed=20261227):
    rng = np.random.default_rng(seed)
    k = w / 1920.0

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wx = (xx + 0.5) / w * FRAME_W - FRAME_W / 2.0
    wy = FRAME_H / 2.0 - (yy + 0.5) / h * FRAME_H

    # ------------------------------------------------------------ wall
    # warm sunlit plaster with a soft key light from the upper left
    lx, ly = -4.6, 2.9
    d = np.sqrt(((wx - lx) * 0.82) ** 2 + (wy - ly) ** 2)
    t = np.exp(-(d / 5.8) ** 2)
    t = np.clip(t * 1.20, 0.0, 1.0)
    wall_dark = np.array([150.0, 122.0, 86.0])
    wall_mid = np.array([208.0, 186.0, 146.0])
    wall_light = np.array([246.0, 234.0, 210.0])
    wall = (wall_dark[None, None, :]
            + (wall_mid - wall_dark)[None, None, :] * (t[:, :, None] ** 0.75)
            + (wall_light - wall_mid)[None, None, :] * (t[:, :, None] ** 2.2))
    wall += _noise(rng, (h, w), 90 * k, 10.0)[:, :, None]
    wall += _noise(rng, (h, w), 14 * k, 3.0)[:, :, None]

    # dado rail (horizontal moulding) and two subtle wall panels
    dado_y = -0.55
    rail = np.exp(-((wy - dado_y) / 0.045) ** 2)
    wall -= rail[:, :, None] * 14.0
    wall += np.exp(-((wy - (dado_y + 0.085)) / 0.035) ** 2)[:, :, None] * 12.0
    for px in (-4.4, 4.4):
        panel_v = np.exp(-((wx - px) / 0.03) ** 2) * _smoothstep(dado_y, dado_y + 0.2, wy)
        wall -= panel_v[:, :, None] * 9.0
    # wall corners fall darker
    wall *= (1.0 - 0.16 * _smoothstep(3.5, 7.1, np.abs(wx)))[:, :, None]

    # ------------------------------------------------------------ baseboard
    bb_top, bb_bot = SEAM_Y + 0.17, SEAM_Y
    bb_mask = ((wy <= bb_top) & (wy >= bb_bot)).astype(np.float32)
    bb_t = np.clip((wy - bb_bot) / (bb_top - bb_bot), 0.0, 1.0)
    bb_col = (np.array([92.0, 62.0, 36.0])[None, None, :]
              + np.array([70.0, 48.0, 26.0])[None, None, :] * bb_t[:, :, None])
    bb_hi = np.exp(-((wy - (bb_top - 0.025)) / 0.022) ** 2)[:, :, None]
    bb_col = bb_col + bb_hi * np.array([70.0, 56.0, 38.0])[None, None, :]
    wall = wall * (1.0 - bb_mask[:, :, None]) + bb_col * bb_mask[:, :, None]

    # soft contact shadow on the wall just above the baseboard
    wall *= (1.0 - 0.14 * np.exp(-((wy - (bb_top + 0.05)) / 0.05) ** 2))[:, :, None]

    # ------------------------------------------------------------ floor
    fy = np.clip((SEAM_Y - wy) / (FRAME_H / 2.0 - SEAM_Y), 0.0, 1.0)
    floor_far = np.array([118.0, 82.0, 48.0])
    floor_near = np.array([186.0, 139.0, 88.0])
    floor = floor_far[None, None, :] + (floor_near - floor_far)[None, None, :] * (fy[:, :, None] ** 0.8)
    # key light pool on the floor (left of centre)
    pool = np.exp(-(((wx + 1.4) / 5.0) ** 2 + ((wy + 3.42) / 0.42) ** 2))
    floor += pool[:, :, None] * np.array([42.0, 32.0, 18.0])[None, None, :]
    # darker toward the left / right edges of the floor
    floor *= (1.0 - 0.22 * _smoothstep(3.2, 7.1, np.abs(wx)))[:, :, None]
    # shadow band right under the baseboard
    floor *= (1.0 - 0.30 * np.exp(-np.clip((SEAM_Y - wy) / 0.09, 0.0, 6.0)))[:, :, None]
    floor += _noise(rng, (h, w), 60 * k, 8.0)[:, :, None]

    floor_mask = (wy < SEAM_Y).astype(np.float32)
    img = wall * (1.0 - floor_mask[:, :, None]) + floor * floor_mask[:, :, None]
    img = np.clip(img, 0, 255).astype(np.uint8)

    pil = Image.fromarray(img, "RGB").convert("RGBA")
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)

    def wy_px(y):
        return (FRAME_H / 2.0 - y) / FRAME_H * h

    def wx_px(x):
        return (x + FRAME_W / 2.0) / FRAME_W * w

    # plank seams fanning from a vanishing point behind the room.
    # Draw them only on the floor (below the wall/floor seam).
    vpx, vpy = 0.0, 1.6
    lw = max(1, int(round(3.0 * k)))
    for i in range(-14, 15):
        bx = i * 1.25
        t_seam = (vpy - SEAM_Y) / (vpy - (-4.35))
        sx_at = vpx + (bx - vpx) * t_seam
        dr.line([wx_px(sx_at), wy_px(SEAM_Y), wx_px(bx), wy_px(-4.35)],
                fill=(58, 36, 18, 88), width=lw)
    # horizontal plank joints in perspective
    for j, yy_w in enumerate((-3.05, -3.30, -3.66)):
        dr.line([0, wy_px(yy_w), w, wy_px(yy_w)],
                fill=(58, 36, 18, 40), width=max(1, int(round(2.0 * k))))
    # soft light reflection on the polished floor
    dr.ellipse([wx_px(-4.4), wy_px(-3.34), wx_px(0.8), wy_px(-3.92)],
               fill=(255, 236, 200, 12))

    lay = lay.filter(ImageFilter.GaussianBlur(radius=max(0.6, 0.8 * k)))
    pil = Image.alpha_composite(pil, lay).convert("RGB")
    # very light depth-of-field softness so the room sits behind the action
    pil = pil.filter(ImageFilter.GaussianBlur(radius=max(1.0, 1.4 * k)))

    out = ASSETS_DIR / f"room_bg_{w}x{h}.png"
    pil.save(out, optimize=True)
    return out


def make_vignette(w, h):
    """Soft dark corner vignette as RGBA (transparent centre)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.5) * 2.0
    r = np.sqrt((nx * 0.92) ** 2 + (ny * 1.02) ** 2)
    a = _smoothstep(0.62, 1.45, r) * 0.46
    alpha = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = 22
    rgba[:, :, 1] = 15
    rgba[:, :, 2] = 10
    rgba[:, :, 3] = alpha
    img = Image.fromarray(rgba, "RGBA")
    out = ASSETS_DIR / f"vignette_{w}x{h}.png"
    img.save(out, optimize=True)
    return out


def ensure_assets(w, h, force=False):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    bg = ASSETS_DIR / f"room_bg_{w}x{h}.png"
    vig = ASSETS_DIR / f"vignette_{w}x{h}.png"
    if force or not bg.exists():
        make_room_background(w, h)
    if force or not vig.exists():
        make_vignette(w, h)
    return bg, vig


if __name__ == "__main__":
    import sys
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 2560
    H = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
    bg, vig = ensure_assets(W, H, force=True)
    print("room backdrop:", bg)
    print("vignette     :", vig)
