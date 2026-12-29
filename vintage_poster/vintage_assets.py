"""vintage_poster/vintage_assets.py

Procedural assets for the vintage poster style:

  * paper_bg_{w}x{h}.png    - aged cream poster stock: mottle, paper fibre,
                              foxing stains and a warm aged edge
  * halftone_{w}x{h}.png    - 45 degree dot screen (RGBA, transparent gaps)
                              used as the printed screen tint
  * poster_frame_{w}x{h}.png- decorative printed poster border: heavy brown
                              rule, thin teal rule, mustard corner blocks and
                              small registration marks
  * paper_grain_{w}x{h}.png - paper fibre texture for a multiply pass
  * edge_burn_{w}x{h}.png   - warm darkened paper edges (RGBA, transparent
                              centre) printed over the finished frame

World mapping: x in [-7.111, 7.111], y in [-4, 4], centre at (0, 0).
Everything comes from fixed seeds so renders are reproducible.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

FRAME_W = 14.2222
FRAME_H = 8.0

PAPER = (239, 224, 192)        # #EFE0C0
INK = (51, 38, 28)             # #33261C
TEAL = (46, 107, 107)          # #2E6B6B
MUSTARD = (217, 162, 39)       # #D9A227
RED = (178, 58, 46)            # #B23A2E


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


def make_paper_background(w, h, seed=20261229):
    """Aged poster stock: warm cream with fibre, mottle, foxing and edge age."""
    rng = np.random.default_rng(seed)
    k = w / 1920.0
    base = np.array([243.0, 230.0, 201.0], dtype=np.float32)

    mottle = _noise_rect(rng, w, h, 150 * k, 150 * k) * 0.030
    cloud = _noise_rect(rng, w, h, 55 * k, 42 * k) * 0.022
    fibre = _noise_rect(rng, w, h, 7 * k, 1.2 * k) * 0.018
    tooth = rng.normal(0.0, 0.010, (h, w)).astype(np.float32)

    lum = 1.0 + mottle + cloud + fibre + tooth

    # ---- foxing: a few soft brown age spots ----
    fox = np.zeros((h, w), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for _ in range(14):
        cx = rng.uniform(0, w)
        cy = rng.uniform(0, h)
        rx = rng.uniform(18, 90) * k
        ry = rx * rng.uniform(0.5, 1.5)
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        fox += np.exp(-d * 2.2) * rng.uniform(0.25, 0.75)
    fox = np.clip(fox, 0.0, 1.4)

    # ---- aged edges: warmer and darker toward the trim ----
    nx = (xx / w - 0.5) * 2.0
    ny = (yy / h - 0.5) * 2.0
    edge = np.clip(np.maximum(np.abs(nx), np.abs(ny)) - 0.72, 0.0, 0.30) / 0.30
    lum *= 1.0 - 0.16 * edge

    img = base[None, None, :] * lum[:, :, None]
    # foxing pulls the colour toward brown
    img[:, :, 0] *= 1.0 - 0.05 * fox
    img[:, :, 1] *= 1.0 - 0.14 * fox
    img[:, :, 2] *= 1.0 - 0.24 * fox
    # edge age: warm the border
    img[:, :, 0] *= 1.0 + 0.03 * edge
    img[:, :, 2] *= 1.0 - 0.10 * edge

    out = np.clip(img, 0, 255).astype(np.uint8)
    path = ASSETS_DIR / f"paper_bg_{w}x{h}.png"
    Image.fromarray(out, "RGB").save(path, optimize=True)
    return path


def make_halftone(w, h, pitch=None, opacity=0.18, seed=20261229):
    """45 degree dot screen as RGBA: ink dots, transparent gaps.

    The dot size varies slowly across the frame so the tint looks uneven,
    the way an old press prints.
    """
    if pitch is None:
        pitch = max(4.0, w / 190.0)
    rng = np.random.default_rng(seed + 7)
    k = w / 1920.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # dot lattice rotated 45 degrees
    c = 0.70710678
    u = (xx + yy) * c / pitch
    v = (xx - yy) * c / pitch
    du = np.abs(u - np.round(u))
    dv = np.abs(v - np.round(v))
    d = np.sqrt(du * du + dv * dv)          # 0 at a dot centre

    # uneven ink density
    var = _noise_rect(rng, w, h, 260 * k, 260 * k)
    radius = np.clip(0.40 + 0.10 * var, 0.20, 0.62)
    # soft dot edge (a press dot is slightly ragged, not a hard circle)
    dot = np.clip((radius - d) / 0.16, 0.0, 1.0)
    dot = dot * dot * (3.0 - 2.0 * dot)

    alpha = np.clip(dot * opacity * 255.0, 0, 255).astype(np.uint8)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = INK[0]
    rgba[:, :, 1] = INK[1]
    rgba[:, :, 2] = INK[2]
    rgba[:, :, 3] = alpha
    path = ASSETS_DIR / f"halftone_{w}x{h}.png"
    Image.fromarray(rgba, "RGBA").save(path, optimize=True)
    return path


def make_paper_grain(w, h, seed=20261230):
    """Paper fibre texture, mean ~0.985, used as a multiply overlay."""
    rng = np.random.default_rng(seed)
    k = w / 1920.0
    blotch = _noise_rect(rng, w, h, 70 * k, 70 * k) * 0.026
    fibre = _noise_rect(rng, w, h, 6 * k, 1.1 * k) * 0.020
    grain = rng.normal(0.0, 0.012, (h, w)).astype(np.float32)

    lum = 0.985 + blotch + fibre + grain
    r = np.clip(lum * 255.0, 205, 255)
    g = np.clip(lum * 246.0, 198, 255)
    b = np.clip(lum * 228.0, 182, 255)
    img = np.stack([r, g, b], axis=-1).astype(np.uint8)
    path = ASSETS_DIR / f"paper_grain_{w}x{h}.png"
    Image.fromarray(img, "RGB").save(path, optimize=True)
    return path


def make_poster_frame(w, h, inset_frac=0.030, bottom_frac=0.012):
    """Printed poster border: heavy brown rule, thin teal rule, mustard corner
    blocks, small red diamonds and registration marks.

    The bottom margin is narrower than the other three so the caption plate
    at the bottom of the frame sits inside the border and is not crossed by
    the printed rule."""
    k = w / 1920.0
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)

    inset = int(round(w * inset_frac))
    b_inset = int(round(w * bottom_frac))
    lw = max(2, int(round(4.4 * k)))         # heavy outer rule
    tw = max(1, int(round(1.6 * k)))         # thin teal rule

    def border(side_pad, bot_pad, width, colour):
        l, t, r, b = side_pad, side_pad, w - 1 - side_pad, h - 1 - bot_pad
        dr.line([l, t, r, t], fill=colour, width=width)       # top
        dr.line([l, b, r, b], fill=colour, width=width)       # bottom
        dr.line([l, t, l, b], fill=colour, width=width)       # left
        dr.line([r, t, r, b], fill=colour, width=width)       # right

    # heavy ink rule, then the thin teal rule inside it
    border(inset, b_inset, lw, INK + (235,))
    gap = int(round(11 * k))
    border(inset + gap, b_inset + gap, tw, TEAL + (190,))

    # ---- corner blocks (mustard square + red diamond) ----
    blk = int(round(26 * k))
    for (cx, cy) in ((inset, inset), (w - 1 - inset, inset),
                     (inset, h - 1 - b_inset), (w - 1 - inset, h - 1 - b_inset)):
        dr.rectangle([cx - blk, cy - blk, cx + blk, cy + blk], fill=MUSTARD + (235,))
        dr.rectangle([cx - blk, cy - blk, cx + blk, cy + blk],
                     outline=INK + (235,), width=max(1, int(round(2.0 * k))))
        dm = int(round(12 * k))
        dr.polygon([(cx, cy - dm), (cx + dm, cy), (cx, cy + dm), (cx - dm, cy)],
                   fill=RED + (235,))

    # ---- mid-edge ornaments: three small ink ticks each side ----
    tick = int(round(9 * k))
    span_x = w - 2 * inset
    span_y = (h - 1 - b_inset) - inset
    for i in range(1, 4):
        fx = inset + span_x * i / 4.0
        fy = inset + span_y * i / 4.0
        for (x, y) in ((fx, inset), (fx, h - 1 - b_inset),
                       (inset, fy), (w - 1 - inset, fy)):
            dr.ellipse([x - tick * 0.35, y - tick * 0.35,
                        x + tick * 0.35, y + tick * 0.35], fill=INK + (200,))

    # ---- registration marks in the top margin ----
    rm = int(round(12 * k))
    for (cx, cy) in ((int(w * 0.18), inset // 2), (int(w * 0.82), inset // 2)):
        dr.line([cx - rm, cy, cx + rm, cy], fill=TEAL + (200,),
                width=max(1, int(round(1.4 * k))))
        dr.line([cx, cy - rm, cx, cy + rm], fill=TEAL + (200,),
                width=max(1, int(round(1.4 * k))))

    # soften the print a touch so it sits on the paper, not on top of it
    img = img.filter(ImageFilter.GaussianBlur(radius=max(0.3, 0.55 * k)))
    path = ASSETS_DIR / f"poster_frame_{w}x{h}.png"
    img.save(path, optimize=True)
    return path


def make_edge_burn(w, h):
    """Warm darkened paper edge as RGBA (transparent centre)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = np.abs((xx / w - 0.5) * 2.0)
    ny = np.abs((yy / h - 0.5) * 2.0)
    m = np.maximum(nx, ny)
    a = np.clip((m - 0.82) / 0.18, 0.0, 1.0) ** 1.6 * 0.34
    # corners collect more ink
    r = np.sqrt(nx * nx + ny * ny)
    a = np.clip(a + np.clip((r - 1.04) / 0.40, 0.0, 1.0) ** 1.5 * 0.26, 0.0, 0.6)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = 74
    rgba[:, :, 1] = 52
    rgba[:, :, 2] = 34
    rgba[:, :, 3] = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    path = ASSETS_DIR / f"edge_burn_{w}x{h}.png"
    Image.fromarray(rgba, "RGBA").save(path, optimize=True)
    return path


def ensure_assets(w, h, pitch=None, halftone_opacity=0.18, inset_frac=0.030,
                  bottom_frac=0.012, force=False):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "paper": ASSETS_DIR / f"paper_bg_{w}x{h}.png",
        "halftone": ASSETS_DIR / f"halftone_{w}x{h}.png",
        "frame": ASSETS_DIR / f"poster_frame_{w}x{h}.png",
        "grain": ASSETS_DIR / f"paper_grain_{w}x{h}.png",
        "burn": ASSETS_DIR / f"edge_burn_{w}x{h}.png",
    }
    if force or not files["paper"].exists():
        make_paper_background(w, h)
    if force or not files["halftone"].exists():
        make_halftone(w, h, pitch=pitch, opacity=halftone_opacity)
    if force or not files["frame"].exists():
        make_poster_frame(w, h, inset_frac=inset_frac, bottom_frac=bottom_frac)
    if force or not files["grain"].exists():
        make_paper_grain(w, h)
    if force or not files["burn"].exists():
        make_edge_burn(w, h)
    return (files["paper"], files["halftone"], files["frame"],
            files["grain"], files["burn"])


if __name__ == "__main__":
    import sys

    W = int(sys.argv[1]) if len(sys.argv) > 1 else 2560
    H = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
    for p in ensure_assets(W, H, force=True):
        print("vintage asset:", p)
