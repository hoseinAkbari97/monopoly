"""neon_style/neon_render.py

Dark neon vector colour pass for Manim's Cairo renderer.

The scene animators keep their original drawing code and palette.  This patch
intercepts every fill and stroke and remaps it to the neon palette:

  * light panels (paper, cards, dice, white clothing) -> deep indigo panels
  * dark ink (hair, limbs, outlines, pupils, poles) -> electric cyan
  * saturated colours (vests, flames, money, gems) -> vivid neon hues
  * large backdrops (room, blackboard, full-screen plates) -> near-black
    tinted panels so the scene stays dark
  * text -> ice white or the bright neon version of its colour

Outlines are kept crisp and slightly stronger; the soft glow is added later
by compose_neon.py (bloom pass).

Call install() before rendering and uninstall() after.
"""

import colorsys

import cairo

from manim.camera.camera import Camera, LINE_JOIN_MAP, CAP_STYLE_MAP
from manim.mobject.text.text_mobject import MarkupText, Text

try:
    from manim.mobject.svg.svg_mobject import SVGMobject
except Exception:  # pragma: no cover
    SVGMobject = ()

_TEXT_TYPES = (Text, MarkupText, SVGMobject)

_ORIG_FILL = None
_ORIG_STROKE = None
_ORIG_TEXT_INIT = None
_ORIG_MARKUP_INIT = None

ICE = (0.86, 0.97, 1.0)
CYAN = (0.0, 0.90, 1.0)


def _is_text(m):
    # Manim flattens Text into glyph sub-paths before drawing, so the parent
    # Text type is lost at draw time.  Tag the whole glyph family at creation.
    if getattr(m, "_neon_text", False):
        return True
    try:
        return isinstance(m, _TEXT_TYPES)
    except Exception:
        return False


def _mark_text_family(text_obj):
    try:
        text_obj._neon_text = True
        for sub in text_obj.family_members_with_points():
            sub._neon_text = True
    except Exception:
        pass


def _text_init_with_tag(orig):
    def _init(self, *args, **kwargs):
        orig(self, *args, **kwargs)
        _mark_text_family(self)

    return _init


def _rgb_to_hsv(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(max(0.0, r), max(0.0, g), max(0.0, b))
    return h * 360.0, s, v


def _hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb((h % 360.0) / 360.0, min(1.0, s), min(1.0, v))
    return (r, g, b)


def _neon_hue(h, s=0.9, v=1.0):
    """Bright electric version of a hue."""
    h = h % 360.0
    if h < 15 or h >= 345:
        return _hsv(340, 0.86, 1.0)      # hot pink-red
    if h < 42:
        return _hsv(18, 0.86, 1.0)       # neon orange
    if h < 72:
        return _hsv(45, 0.84, 1.0)       # electric amber
    if h < 165:
        return _hsv(135, 0.74, 1.0)      # neon lime-green
    if h < 200:
        return _hsv(188, 0.86, 1.0)      # electric cyan
    if h < 255:
        return _hsv(220, 0.82, 1.0)      # electric blue
    if h < 295:
        return _hsv(268, 0.78, 1.0)      # violet
    if h < 330:
        return _hsv(312, 0.82, 1.0)      # magenta
    return _hsv(334, 0.78, 1.0)          # hot pink


def _deep_panel(h, s, brightness=1.0):
    """Near-black tinted panel for large surfaces and backdrops."""
    h = h % 360.0
    if s < 0.18:
        c = (0.045, 0.062, 0.15)
    elif h < 18 or h >= 335:
        c = (0.14, 0.035, 0.085)
    elif h < 50:
        c = (0.17, 0.08, 0.085) if s > 0.34 else (0.06, 0.08, 0.19)
    elif h < 72:
        c = (0.14, 0.095, 0.035)
    elif h < 165:
        c = (0.03, 0.11, 0.085)
    elif h < 200:
        c = (0.02, 0.075, 0.13)
    elif h < 258:
        c = (0.04, 0.058, 0.17)
    elif h < 300:
        c = (0.085, 0.045, 0.17)
    else:
        c = (0.15, 0.04, 0.15)
    k = 0.85 + 0.30 * max(0.0, min(1.0, brightness))
    return tuple(min(1.0, x * k) for x in c)


def _text_colour(h, s, v):
    # dark ink text -> ice white; coloured text -> bright neon hue
    if v < 0.36:
        if s > 0.55 and not (15 <= h <= 58):
            return _neon_hue(h, s, 1.0)
        return ICE
    if s > 0.42:
        c = _neon_hue(h, s, 1.0)
        # mix a little white so small letters stay readable
        return tuple(0.82 * x + 0.18 for x in c)
    return ICE


def _neon_fill(r, g, b, a, size, is_text):
    if a <= 1e-4:
        return (r, g, b, a)
    h, s, v = _rgb_to_hsv(r, g, b)

    if is_text:
        nr, ng, nb = _text_colour(h, s, v)
        return (nr, ng, nb, a)

    # ---- dark source colours: ink lines, pupils, hair, shoes, panels ----
    if v < 0.36:
        if a < 0.52:
            # contact shadows / soft shades stay dark so they do not glow
            return (0.008, 0.012, 0.035, a)
        is_ink = (s < 0.36) or (16 <= h <= 55 and s < 0.74 and v < 0.29)
        if is_ink and size <= 1.7:
            return (CYAN[0], CYAN[1], CYAN[2], a)
        nr, ng, nb = _deep_panel(h, s, brightness=v / 0.36)
        return (nr, ng, nb, a)

    # ---- light source colours: paper, cards, dice, white clothes ----
    if v > 0.66 and s < 0.52:
        if size < 0.32 or a < 0.55:
            if a < 0.55:
                # soft light beams / glows become translucent cyan haze
                return (0.42, 0.78, 1.0, min(1.0, a * 1.20))
            if 32 <= h <= 72 and s > 0.30:
                return (1.0, 0.88, 0.56, a)      # warm star / highlight
            return (ICE[0], ICE[1], ICE[2], a)
        nr, ng, nb = _deep_panel(h, s, brightness=0.55 + v * 0.45)
        return (nr, ng, nb, a)

    # ---- mid greys and muted colours become dark blue-steel ----
    if s < 0.24:
        return (0.08, 0.11, 0.24, a)

    # ---- saturated colours: large areas dark, small details neon ----
    if size > 2.6:
        nr, ng, nb = _deep_panel(h, s, brightness=v)
        return (nr, ng, nb, a)
    nr, ng, nb = _neon_hue(h, s, v)
    # keep big-ish fills a little richer and less white-hot
    if size > 1.2:
        nr, ng, nb = (nr * 0.82, ng * 0.82, nb * 0.82)
    return (min(1.0, nr), min(1.0, ng), min(1.0, nb), a)


def _neon_stroke(r, g, b, a):
    if a <= 1e-4:
        return (r, g, b, a)
    h, s, v = _rgb_to_hsv(r, g, b)
    # dark ink outlines and poles -> electric cyan
    if v < 0.40 and (s < 0.36 or (15 <= h <= 58 and s < 0.76)):
        nr, ng, nb = CYAN
    elif v > 0.78 and s < 0.28:
        nr, ng, nb = ICE
    else:
        nr, ng, nb = _neon_hue(h, s, v)
    # keep original transparency, but never let a bright line get too dim
    na = min(1.0, a * 1.28) if a < 0.82 else a
    return (nr, ng, nb, na)


def _apply_neon_fill(self, ctx, vmobject):
    try:
        rgbas = self.get_fill_rgbas(vmobject)
    except Exception:
        return _ORIG_FILL(self, ctx, vmobject)
    if rgbas is None or len(rgbas) != 1:
        return _ORIG_FILL(self, ctx, vmobject)
    r, g, b, a = (float(x) for x in rgbas[0])
    if a <= 1e-4:
        return _ORIG_FILL(self, ctx, vmobject)
    try:
        pts = self.transform_points_pre_display(vmobject, vmobject.points)
        if len(pts) == 0:
            size = 0.0
        else:
            size = max(float(pts[:, 0].max() - pts[:, 0].min()),
                       float(pts[:, 1].max() - pts[:, 1].min()))
    except Exception:
        size = 0.0
    nr, ng, nb, na = _neon_fill(r, g, b, a, size, _is_text(vmobject))
    # cairo expects reversed rgb channel order
    ctx.set_source_rgba(nb, ng, nr, na)
    ctx.fill_preserve()
    return self


def _apply_neon_stroke(self, ctx, vmobject, background=False):
    if background:
        return _ORIG_STROKE(self, ctx, vmobject, background)
    try:
        width = vmobject.get_stroke_width(background)
        rgbas = self.get_stroke_rgbas(vmobject, background=background)
    except Exception:
        return _ORIG_STROKE(self, ctx, vmobject, background)
    if not width or rgbas is None or len(rgbas) < 1:
        return _ORIG_STROKE(self, ctx, vmobject, background)
    r, g, b, a = (float(x) for x in rgbas[0])
    nr, ng, nb, na = _neon_stroke(r, g, b, a)
    if na <= 1e-4:
        return self
    ctx.set_source_rgba(nb, ng, nr, na)
    # a small boost so the neon edges stay crisp after bloom and scaling
    ctx.set_line_width(width * self.cairo_line_width_multiple * 1.10)
    try:
        ctx.set_line_join(LINE_JOIN_MAP[vmobject.joint_type])
        ctx.set_line_cap(CAP_STYLE_MAP[vmobject.cap_style])
    except Exception:
        pass
    ctx.stroke_preserve()
    return self


def install():
    """Patch the Cairo camera once with the neon colour pass."""
    global _ORIG_FILL, _ORIG_STROKE, _ORIG_TEXT_INIT, _ORIG_MARKUP_INIT
    if _ORIG_FILL is not None:
        return
    _ORIG_FILL = Camera.apply_fill
    _ORIG_STROKE = Camera.apply_stroke
    Camera.apply_fill = _apply_neon_fill
    Camera.apply_stroke = _apply_neon_stroke
    # tag every glyph path of new Text / MarkupText objects as text
    _ORIG_TEXT_INIT = Text.__init__
    _ORIG_MARKUP_INIT = MarkupText.__init__
    Text.__init__ = _text_init_with_tag(_ORIG_TEXT_INIT)
    MarkupText.__init__ = _text_init_with_tag(_ORIG_MARKUP_INIT)


def uninstall():
    """Restore the original Cairo camera methods."""
    global _ORIG_FILL, _ORIG_STROKE, _ORIG_TEXT_INIT, _ORIG_MARKUP_INIT
    if _ORIG_FILL is None:
        return
    Camera.apply_fill = _ORIG_FILL
    Camera.apply_stroke = _ORIG_STROKE
    if _ORIG_TEXT_INIT is not None:
        Text.__init__ = _ORIG_TEXT_INIT
        _ORIG_TEXT_INIT = None
    if _ORIG_MARKUP_INIT is not None:
        MarkupText.__init__ = _ORIG_MARKUP_INIT
        _ORIG_MARKUP_INIT = None
    _ORIG_FILL = None
    _ORIG_STROKE = None
