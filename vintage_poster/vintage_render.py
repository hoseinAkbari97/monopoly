"""vintage_poster/vintage_render.py

Five-ink vintage poster colour pass for Manim's Cairo renderer.

The scene animators keep their original drawing code and palette.  This patch
intercepts every fill and stroke at draw time and pulls it onto a small
screenprint ink set, so the whole film prints like a 1950s travel poster:

  * light panels (paper, cards, dice, white clothes) -> aged paper cream
  * dark ink (hair, limbs, pupils, outline strokes)   -> dark brown ink
  * saturated colours (vests, money, flames, gems)    -> brick red, mustard,
                                                         teal, navy, sage or
                                                         faded salmon
  * text -> brown ink on a light plate, paper cream on a dark plate
  * outlines are drawn heavier than the source (block-print edges)

The dot screen, paper grain, poster frame and warm faded grade are added
later by compose_vintage.py.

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

# ---- the ink set (sRGB 0..1) ----
PAPER = (0.945, 0.898, 0.780)          # #F1E5C7 aged cream stock
PAPER_DEEP = (0.878, 0.816, 0.667)     # #E0D0AA shaded paper panel
INK = (0.200, 0.149, 0.110)            # #33261C brown printing ink
RED = (0.698, 0.227, 0.180)            # #B23A2E brick red
MUSTARD = (0.851, 0.635, 0.153)        # #D9A227 poster yellow
TEAL = (0.180, 0.420, 0.420)           # #2E6B6B sea teal
NAVY = (0.157, 0.314, 0.420)           # #28506B deep ink blue
SAGE = (0.424, 0.541, 0.369)           # #6C8A5E olive green
PINK = (0.816, 0.549, 0.455)           # #D08C74 faded salmon
ORANGE = (0.780, 0.360, 0.130)         # #C75C21 warm orange overprint
TAN = (0.800, 0.560, 0.400)            # #CC8F66 warm skin / brown overprint


def _is_text(m):
    # Manim flattens Text into glyph sub-paths before drawing, so the parent
    # Text type is lost at draw time.  Tag the whole glyph family at creation.
    if getattr(m, "_vintage_text", False):
        return True
    try:
        return isinstance(m, _TEXT_TYPES)
    except Exception:
        return False


def _mark_text_family(text_obj):
    try:
        text_obj._vintage_text = True
        for sub in text_obj.family_members_with_points():
            sub._vintage_text = True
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


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return (a[0] + (b[0] - a[0]) * t,
            a[1] + (b[1] - a[1]) * t,
            a[2] + (b[2] - a[2]) * t)


def _poster_ink(h, s, v):
    """Nearest screenprint ink for a saturated source colour."""
    h = h % 360.0
    if h < 16 or h >= 338:
        ink = RED
    elif h < 50:
        # warm range: muted warm tones are skin / brown, vivid ones ink
        if s < 0.62:
            ink = TAN
        elif h < 34:
            ink = ORANGE
        else:
            ink = MUSTARD
    elif h < 72:
        ink = MUSTARD
    elif h < 158:
        ink = SAGE
    elif h < 196:
        ink = TEAL
    elif h < 252:
        ink = NAVY
    elif h < 300:
        ink = NAVY if v < 0.72 else TEAL
    elif h < 340:
        ink = RED
    else:
        ink = PINK
    # thin ink films print lighter; heavy solids print denser
    return _mix(PAPER, ink, 0.82 + 0.18 * min(1.0, s))


def _shaded(ink):
    """A darker overprint of an ink, used for coloured outlines."""
    return _mix(ink, INK, 0.45)


def _vintage_fill(r, g, b, a, size, is_text):
    if a <= 1e-4:
        return (r, g, b, a)
    h, s, v = _rgb_to_hsv(r, g, b)

    # ---- lettering: ink on light paper, paper on dark plates ----
    if is_text:
        if v < 0.60 or s > 0.55:
            if v < 0.60:
                return (INK[0], INK[1], INK[2], a)
            return (_shaded(_poster_ink(h, s, v))[0],
                    _shaded(_poster_ink(h, s, v))[1],
                    _shaded(_poster_ink(h, s, v))[2], a)
        return (PAPER[0], PAPER[1], PAPER[2], a)

    # ---- dark source colours: ink lines, pupils, hair, shoes, panels ----
    if v < 0.38:
        if a < 0.40:
            # soft contact shades stay a light ink wash, never black
            return (INK[0], INK[1], INK[2], min(1.0, a * 1.6))
        if s < 0.40 or (16 <= h <= 58 and s < 0.80):
            # ink, not a coloured panel (outlines, poles, hair, shoes)
            return (INK[0], INK[1], INK[2], a)
        nr, ng, nb = _shaded(_poster_ink(h, s, v))
        return (nr, ng, nb, a)

    # ---- light source colours: paper, cards, dice, white clothes ----
    if v > 0.62 and s < 0.55:
        if a < 0.60:
            # light beams / auras become a thin paper wash
            return (PAPER[0], PAPER[1], PAPER[2], min(1.0, a * 1.25))
        if 40 <= h <= 72 and s > 0.34:
            return (MUSTARD[0], MUSTARD[1], MUSTARD[2], a)
        # large light areas read as cream stock, small ones as bright paper
        if size > 2.2:
            return (PAPER_DEEP[0], PAPER_DEEP[1], PAPER_DEEP[2], a)
        return (PAPER[0], PAPER[1], PAPER[2], a)

    # ---- mid greys print as a paper/ink blend, not as grey ----
    if s < 0.22:
        if v > 0.55:
            return (PAPER_DEEP[0], PAPER_DEEP[1], PAPER_DEEP[2], a)
        return (INK[0], INK[1], INK[2], a)

    # ---- saturated colours: flat poster ink ----
    nr, ng, nb = _poster_ink(h, s, v)
    if size > 2.6:
        # large solids get a slightly denser film
        nr, ng, nb = _mix((nr, ng, nb), INK, 0.08)
    return (min(1.0, nr), min(1.0, ng), min(1.0, nb), a)


def _vintage_stroke(r, g, b, a):
    if a <= 1e-4:
        return (r, g, b, a)
    h, s, v = _rgb_to_hsv(r, g, b)
    if v < 0.45 and (s < 0.40 or (15 <= h <= 60 and s < 0.80)):
        nr, ng, nb = INK
    elif v > 0.80 and s < 0.30:
        nr, ng, nb = PAPER
    else:
        nr, ng, nb = _shaded(_poster_ink(h, s, v))
    # block-print edges are a little heavier than the source line
    na = min(1.0, a * 1.15) if a < 0.85 else a
    return (nr, ng, nb, na)


def _apply_vintage_fill(self, ctx, vmobject):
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
    nr, ng, nb, na = _vintage_fill(r, g, b, a, size, _is_text(vmobject))
    # cairo expects reversed rgb channel order
    ctx.set_source_rgba(nb, ng, nr, na)
    ctx.fill_preserve()
    return self


def _apply_vintage_stroke(self, ctx, vmobject, background=False):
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
    nr, ng, nb, na = _vintage_stroke(r, g, b, a)
    if na <= 1e-4:
        return self
    ctx.set_source_rgba(nb, ng, nr, na)
    # heavier line so the print edges read as real ink under the halftone
    ctx.set_line_width(width * self.cairo_line_width_multiple * 1.30)
    try:
        ctx.set_line_join(LINE_JOIN_MAP[vmobject.joint_type])
        ctx.set_line_cap(CAP_STYLE_MAP[vmobject.cap_style])
    except Exception:
        pass
    ctx.stroke_preserve()
    return self


def install():
    """Patch the Cairo camera once with the vintage poster colour pass."""
    global _ORIG_FILL, _ORIG_STROKE, _ORIG_TEXT_INIT, _ORIG_MARKUP_INIT
    if _ORIG_FILL is not None:
        return
    _ORIG_FILL = Camera.apply_fill
    _ORIG_STROKE = Camera.apply_stroke
    Camera.apply_fill = _apply_vintage_fill
    Camera.apply_stroke = _apply_vintage_stroke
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
