"""paper_style/paper_render.py

Turns the flat Manim vector foreground into a handmade paper-collage look,
close to sample2.jpg:

  * every filled shape is filled with a real material texture (felt, ribbed /
    corrugated paper, knit, woven cloth, dimpled paper towel, mottled painted
    paper, kraft paper, ...), chosen from the shape's fill colour
  * filled pieces get a thin tone-on-tone cut edge instead of the thick dark
    cartoon outline (small drawn features such as glasses, pupils and text
    keep their dark ink lines)
  * shape edges get a small, smooth "hand-cut" wobble

All of it is done inside Cairo while Manim renders, so the textures are
clipped exactly to each shape, move/rotate with it and stay sharp at any
resolution. Install it with `install()` before building the scene.
"""

import math

import cairo
import numpy as np

import manim.camera.camera as _cam_mod
from manim.camera.camera import Camera, LINE_JOIN_MAP, CAP_STYLE_MAP

TILE = 768
BASE_WIDTH = 1920.0          # texture pixel scale is defined for a 1920-wide frame

# --------------------------------------------------------------------------
# 1. tileable material textures (luminance multipliers around 1.0)
# --------------------------------------------------------------------------

def _periodic_noise(rng, n, sigma, aniso=(1.0, 1.0)):
    """Seamless gaussian-filtered noise (unit std) on an n x n torus."""
    white = rng.standard_normal((n, n)).astype(np.float32)
    F = np.fft.rfft2(white)
    fy = np.fft.fftfreq(n)[:, None].astype(np.float32)
    fx = np.fft.rfftfreq(n)[None, :].astype(np.float32)
    filt = np.exp(
        -2.0 * (np.pi ** 2) *
        ((fx * sigma * aniso[0]) ** 2 + (fy * sigma * aniso[1]) ** 2)
    )
    out = np.fft.irfft2(F * filt, s=(n, n)).astype(np.float32)
    out -= out.mean()
    out /= (out.std() + 1e-6)
    return out


def build_textures(seed=20261226):
    n = TILE
    rng = np.random.default_rng(seed)
    y = np.arange(n, dtype=np.float32)[:, None]
    x = np.arange(n, dtype=np.float32)[None, :]
    tex = {}

    # --- felt (red felt, dark felt) : dense short fibres + soft clouds ---
    tex["felt"] = 1.0 + (
        0.050 * _periodic_noise(rng, n, 0.9)
        + 0.048 * _periodic_noise(rng, n, 2.4, aniso=(2.2, 1.0))
        + 0.028 * _periodic_noise(rng, n, 12.0)
    )
    tex["dark"] = 1.0 + (
        0.050 * _periodic_noise(rng, n, 1.1)
        + 0.045 * _periodic_noise(rng, n, 2.8, aniso=(2.0, 1.0))
        + 0.024 * _periodic_noise(rng, n, 11.0)
    )

    # --- corrugated / ribbed paper : vertical ridges with a slight wobble ---
    period = 6.0
    wob = period * (
        0.42 * np.sin(2 * np.pi * 2 * y / n + 0.4)
        + 0.24 * np.sin(2 * np.pi * 5 * y / n + 1.7)
        + 0.14 * np.sin(2 * np.pi * 11 * y / n + 0.2)
    )
    ph = 2 * np.pi * x / period + wob
    ridge = np.sin(ph) + 0.22 * np.sin(2 * ph + 0.6)
    tex["corrugated"] = 1.0 + (
        0.095 * ridge
        + 0.030 * _periodic_noise(rng, n, 1.0)
        + 0.028 * _periodic_noise(rng, n, 16.0, aniso=(3.5, 1.0))
    )

    # --- knit / ribbed paper (cream shirts, paper sheets) ---
    period = 4.0
    ph = (
        2 * np.pi * x / period
        + 0.55 * np.sin(2 * np.pi * 3 * y / n + 0.3)
        + 0.45 * np.sin(2 * np.pi * y / 8.0 + 2 * np.pi * x / period)
    )
    tex["knit"] = 1.0 + (
        0.070 * np.sin(ph)
        + 0.032 * _periodic_noise(rng, n, 0.9)
        + 0.026 * _periodic_noise(rng, n, 10.0, aniso=(2.5, 1.0))
    )

    # --- woven cloth / canvas (tan board, brown straps) ---
    p = 4.0
    cross = (
        np.sin(2 * np.pi * x / p) * np.sin(2 * np.pi * y / p)
        + 0.45 * np.sin(2 * np.pi * x / p + 1.2)
        + 0.45 * np.sin(2 * np.pi * y / p + 0.4)
    )
    tex["weave"] = 1.0 + (
        0.050 * cross
        + 0.030 * _periodic_noise(rng, n, 1.0)
        + 0.030 * _periodic_noise(rng, n, 15.0)
    )

    # --- embossed paper towel / tissue (white, pale papers) ---
    p = 8.0
    dimple = (
        np.cos(2 * np.pi * x / p) * np.cos(2 * np.pi * y / p)
        + 0.30 * np.sin(2 * np.pi * x / (p * 3) + 0.5) * np.sin(2 * np.pi * y / (p * 3))
    )
    tex["towel"] = 1.0 + (
        0.050 * dimple
        + 0.040 * _periodic_noise(rng, n, 0.9)
        + 0.028 * _periodic_noise(rng, n, 14.0)
    )

    # --- skin: smooth painted paper with fine grain and soft clouding ---
    tex["skin"] = 1.0 + (
        0.026 * _periodic_noise(rng, n, 1.1)
        + 0.036 * _periodic_noise(rng, n, 12.0, aniso=(3.0, 1.0))
        + 0.022 * _periodic_noise(rng, n, 38.0)
    )

    # --- painted / brushed paper (greens, olive, blues) ---
    tex["painted"] = 1.0 + (
        0.042 * _periodic_noise(rng, n, 1.1)
        + 0.050 * _periodic_noise(rng, n, 9.0, aniso=(4.0, 1.0))
        + 0.036 * _periodic_noise(rng, n, 34.0, aniso=(2.2, 1.5))
    )

    # --- kraft paper (tan, brown wrappers, flat cardboard) ---
    tex["kraft"] = 1.0 + (
        0.045 * _periodic_noise(rng, n, 1.0)
        + 0.040 * _periodic_noise(rng, n, 13.0, aniso=(1.0, 3.5))
        + 0.026 * _periodic_noise(rng, n, 28.0)
    )

    for k in tex:
        tex[k] = np.clip(tex[k], 0.70, 1.26).astype(np.float32)
    return tex


# --------------------------------------------------------------------------
# 2. colour -> material mapping (nearest palette anchor)
# --------------------------------------------------------------------------

_ANCHORS = [
    # main palette (animator_paper.py)
    ((233, 224, 204), "knit"),        # CREAM
    ((242, 234, 216), "towel"),       # WHITE
    ((242, 233, 214), "towel"),       # LIGHT_CREAM
    ((255, 246, 232), "knit"),        # collar white-cream
    ((214, 169, 59), "corrugated"),   # MUSTARD
    ((168, 126, 36), "corrugated"),   # GOLD_DARK
    ((178, 43, 46), "felt"),          # CORAL red felt
    ((108, 124, 59), "painted"),      # TEAL olive green
    ((71, 114, 52), "painted"),       # GREEN
    ((62, 110, 158), "weave"),        # BLUE
    ((200, 179, 138), "kraft"),       # BOARD_TAN
    ((206, 136, 98), "skin"),         # PEACH
    ((194, 123, 86), "skin"),         # PEACH_2
    ((173, 107, 73), "skin"),         # SKIN_SHADOW
    ((200, 106, 84), "skin"),         # CHEEK
    ((42, 29, 19), "dark"),           # DARK ink brown
    ((138, 90, 50), "corrugated"),    # WOOD brown cardboard
    ((78, 53, 32), "dark"),           # WOOD_DARK
    # frequent extra hex colours used inside the scenes
    ((232, 179, 60), "corrugated"),   # yellow
    ((224, 73, 58), "felt"),          # red
    ((223, 240, 216), "towel"),       # pale green-white
    ((243, 201, 105), "corrugated"),  # pale yellow
    ((233, 223, 201), "kraft"),       # paper sheets
    ((217, 199, 167), "kraft"),
    ((210, 196, 166), "kraft"),
    ((63, 150, 210), "painted"),      # wall blue
    ((45, 124, 179), "painted"),      # floor blue
    ((62, 125, 76), "painted"),       # flipper green
    ((255, 242, 176), "corrugated"),  # star yellow
    ((255, 243, 216), "towel"),       # warm white
]
_ANCHOR_ARR = np.array([a[0] for a in _ANCHORS], dtype=np.float32)
_ANCHOR_MAT = [a[1] for a in _ANCHORS]


def material_for(r, g, b):
    """Pick the material whose anchor colour is nearest to (r,g,b) in 0..1."""
    c = np.array([r, g, b], dtype=np.float32) * 255.0
    d = ((_ANCHOR_ARR - c) ** 2).sum(axis=1)
    return _ANCHOR_MAT[int(np.argmin(d))]


# --------------------------------------------------------------------------
# 3. tinted tile surfaces / cairo patterns
# --------------------------------------------------------------------------

_TEXTURES = None
_BUFS = {}
_PATTERNS = {}


def _pattern_for(mat, r, g, b):
    global _TEXTURES
    if _TEXTURES is None:
        _TEXTURES = build_textures()
    key = (mat, int(r * 255.0 + 0.5), int(g * 255.0 + 0.5), int(b * 255.0 + 0.5))
    pat = _PATTERNS.get(key)
    if pat is not None:
        return pat
    t = _TEXTURES[mat]
    col = np.empty((TILE, TILE, 4), dtype=np.uint8)
    # NOTE: Manim's camera pixel buffer is read back with the red and blue
    # channels swapped relative to cairo, so the pattern surface is stored
    # swapped on purpose to land on the exact fill colour in the final frame.
    col[..., 0] = np.clip(r * 255.0 * t, 0, 255).astype(np.uint8)
    col[..., 1] = np.clip(g * 255.0 * t, 0, 255).astype(np.uint8)
    col[..., 2] = np.clip(b * 255.0 * t, 0, 255).astype(np.uint8)
    col[..., 3] = 255
    data = bytearray(col.tobytes())
    surf = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_RGB24, TILE, TILE, TILE * 4)
    _BUFS[key] = data
    pat = cairo.SurfacePattern(surf)
    pat.set_extend(cairo.EXTEND_REPEAT)
    pat.set_filter(cairo.FILTER_BILINEAR)
    _PATTERNS[key] = pat
    _BUFS[key + ("surf",)] = surf
    return pat


# --------------------------------------------------------------------------
# 4. helpers for the camera patch
# --------------------------------------------------------------------------

_TEXT_TYPES = {
    "Text", "MarkupText", "Tex", "MathTex", "SingleStringMathTex",
    "SVGMobject", "VMobjectFromSVGPath",
}


def _is_text(vm):
    return type(vm).__name__ in _TEXT_TYPES


def _luminance(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def _extent(vm):
    pts = getattr(vm, "points", None)
    if pts is None or len(pts) == 0:
        return 0.0
    return float(max(np.ptp(pts[:, 0]), np.ptp(pts[:, 1])))


def _wobble(points):
    """Small coherent displacement so edges look hand-cut, not plotted."""
    pts = points.copy()
    x = pts[:, 0]
    y = pts[:, 1]
    dx = 0.0060 * (
        np.sin(2.1 * y + 0.8)
        + 0.55 * np.sin(4.7 * x + 1.3 * y + 2.0)
        + 0.35 * np.sin(9.1 * y - 3.3 * x)
    )
    dy = 0.0060 * (
        np.cos(1.9 * x + 0.4)
        + 0.55 * np.cos(5.3 * y - 1.1 * x + 0.7)
        + 0.35 * np.cos(8.7 * x + 4.1 * y)
    )
    pts[:, 0] = x + dx
    pts[:, 1] = y + dy
    return pts


# --------------------------------------------------------------------------
# 5. patched camera methods
# --------------------------------------------------------------------------

def _paper_apply_fill(self, ctx, vmobject):
    rgbas = self.get_fill_rgbas(vmobject)
    if rgbas is not None and len(rgbas) == 1:
        r, g, b, a = (float(v) for v in rgbas[0])
        if a > 0.02:
            mat = material_for(r, g, b)
            pat = _pattern_for(mat, r, g, b)
            s = BASE_WIDTH / float(self.frame_width)
            pat.set_matrix(cairo.Matrix(s, 0.0, 0.0, s, 0.0, 0.0))
            if a >= 0.995:
                # fast path: same as Manim's own fill, only with a texture source
                ctx.set_source(pat)
                ctx.fill_preserve()
            else:
                ctx.save()
                ctx.clip_preserve()
                ctx.set_source(pat)
                ctx.paint_with_alpha(min(1.0, a))
                ctx.restore()
            return self
    return _ORIG_APPLY_FILL(self, ctx, vmobject)


def _paper_apply_stroke(self, ctx, vmobject, background=False):
    width = vmobject.get_stroke_width(background)
    if width == 0:
        return self
    rgbas = self.get_stroke_rgbas(vmobject, background=background)
    pattern_override = None
    if (not background and len(rgbas) == 1 and not _is_text(vmobject)):
        sr, sg, sb, sa = (float(v) for v in rgbas[0])
        fill_rgbas = self.get_fill_rgbas(vmobject)
        if fill_rgbas is not None and len(fill_rgbas) == 1:
            fr, fg, fb, fa = (float(v) for v in fill_rgbas[0])
            if fa > 0.5 and _luminance(sr, sg, sb) < 0.24 and _luminance(fr, fg, fb) > 0.10:
                # thick dark outline on a filled paper piece: swap it for a
                # thin, warm, darker shade of the piece's own paper colour.
                # Small pieces (glasses, buttons) stay ink-outlined.
                if _extent(vmobject) > 0.5:
                    k = 0.56
                    pattern_override = (fr * k, fg * k, fb * k, sa)
                    width = width * 0.50
    if pattern_override is not None:
        cr, cg, cb, ca = pattern_override
        ctx.set_source_rgba(cb, cg, cr, ca)
        ctx.set_line_width(width * self.cairo_line_width_multiple)
        ctx.set_line_join(LINE_JOIN_MAP[vmobject.joint_type])
        ctx.set_line_cap(CAP_STYLE_MAP[vmobject.cap_style])
        ctx.stroke_preserve()
        return self
    return _ORIG_APPLY_STROKE(self, ctx, vmobject, background=background)


def _paper_set_cairo_context_path(self, ctx, vmobject):
    points = self.transform_points_pre_display(vmobject, vmobject.points)
    if len(points) == 0:
        return self
    nppcc = vmobject.n_points_per_cubic_curve
    ctx.new_path()
    split_indices = vmobject.get_subpath_split_indices_from_points(points, n_dims=2)
    if len(split_indices) == 0:
        return self

    pts = _wobble(points)
    pts_xy = pts[:, :2].ravel()

    _move_to = ctx.move_to
    _curve_to = ctx.curve_to
    _new_sub_path = ctx.new_sub_path
    _close_path = ctx.close_path

    for start_idx, end_idx in split_indices:
        start_idx = int(start_idx)
        end_idx = int(end_idx)
        if end_idx - start_idx < nppcc:
            continue
        _new_sub_path()
        base = start_idx * 2
        _move_to(pts_xy[base], pts_xy[base + 1])
        for i in range(start_idx, end_idx - nppcc + 1, nppcc):
            b = (i + 1) * 2
            _curve_to(
                pts_xy[b], pts_xy[b + 1],
                pts_xy[b + 2], pts_xy[b + 3],
                pts_xy[b + 4], pts_xy[b + 5],
            )
        if vmobject.consider_points_equals_2d(points[start_idx], points[end_idx - 1]):
            _close_path()
    return self


_ORIG_APPLY_FILL = Camera.apply_fill
_ORIG_APPLY_STROKE = Camera.apply_stroke
_ORIG_SET_PATH = Camera.set_cairo_context_path
_INSTALLED = False


def install():
    """Monkeypatch the Cairo camera once (idempotent)."""
    global _INSTALLED
    if _INSTALLED:
        return
    Camera.apply_fill = _paper_apply_fill
    Camera.apply_stroke = _paper_apply_stroke
    Camera.set_cairo_context_path = _paper_set_cairo_context_path
    _INSTALLED = True


def uninstall():
    global _INSTALLED
    Camera.apply_fill = _ORIG_APPLY_FILL
    Camera.apply_stroke = _ORIG_APPLY_STROKE
    Camera.set_cairo_context_path = _ORIG_SET_PATH
    _INSTALLED = False
