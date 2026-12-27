"""three_d_style/three_d_render.py

3D-look shading patch for Manim's Cairo renderer.

Every filled shape gets a soft directional gradient (lit from the upper
left, shaded on the lower right) so the flat vector art reads as lit 3D
objects.  Dark ink outlines on filled shapes are softened so edges come from
light and shade instead of hard ink lines.  Text and stroke-only lines are
left crisp.

Call install() before rendering and uninstall() after.
"""

import cairo

from manim.camera.camera import Camera
from manim.mobject.text.text_mobject import MarkupText, Text

try:
    from manim.mobject.svg.svg_mobject import SVGMobject
except Exception:  # pragma: no cover
    SVGMobject = ()

_TEXT_TYPES = (Text, MarkupText, SVGMobject)

_ORIG_FILL = None
_ORIG_STROKE = None


def _is_text(m):
    try:
        return isinstance(m, _TEXT_TYPES)
    except Exception:
        return False


def _lum(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def _shade_3d_fill(self, ctx, vmobject):
    if _is_text(vmobject):
        return _ORIG_FILL(self, ctx, vmobject)
    try:
        rgbas = self.get_fill_rgbas(vmobject)
    except Exception:
        return _ORIG_FILL(self, ctx, vmobject)
    if rgbas is None or len(rgbas) != 1:
        return _ORIG_FILL(self, ctx, vmobject)
    r, g, b, a = (float(v) for v in rgbas[0])
    if a <= 1e-4:
        return _ORIG_FILL(self, ctx, vmobject)
    try:
        pts = self.transform_points_pre_display(vmobject, vmobject.points)
    except Exception:
        return _ORIG_FILL(self, ctx, vmobject)
    if len(pts) == 0:
        return _ORIG_FILL(self, ctx, vmobject)
    xmin, ymin = float(pts[:, 0].min()), float(pts[:, 1].min())
    xmax, ymax = float(pts[:, 0].max()), float(pts[:, 1].max())
    size = max(xmax - xmin, ymax - ymin)
    if size < 0.06:
        return _ORIG_FILL(self, ctx, vmobject)

    # gradient along the diagonal: light upper-left -> shadow lower-right
    if size > 5.0:          # screen-size panels: gentle, just a light falloff
        s = 0.10
    else:
        s = 0.30 * min(1.0, 0.45 + 0.55 * size / 1.5)
    lum = _lum(r, g, b)
    if lum < 0.18:          # don't crush already dark colours to black
        s *= 0.35
    lf = 1.0 + s * 1.00
    df = 1.0 - s * 1.35
    light = (
        min(1.0, r * lf + 0.04 * s),
        min(1.0, g * lf + 0.035 * s),
        min(1.0, b * lf + 0.025 * s),
    )
    dark = (r * df, g * df, b * df)

    x0, y0 = xmin, ymax
    x1, y1 = xmax, ymin
    if abs(x1 - x0) + abs(y1 - y0) < 1e-6:
        return _ORIG_FILL(self, ctx, vmobject)
    try:
        # rgbas come in Manim's channel order; Cairo needs it reversed
        # (same reversal as Camera.set_cairo_context_color).
        pat = cairo.LinearGradient(x0, y0, x1, y1)
        pat.add_color_stop_rgba(0.0, light[2], light[1], light[0], a)
        pat.add_color_stop_rgba(0.46, b, g, r, a)
        pat.add_color_stop_rgba(1.0, dark[2], dark[1], dark[0], a)
        ctx.set_source(pat)
        ctx.fill_preserve()
    except Exception:
        return _ORIG_FILL(self, ctx, vmobject)


def _shade_3d_stroke(self, ctx, vmobject, background=False):
    if background or _is_text(vmobject):
        return _ORIG_STROKE(self, ctx, vmobject, background)
    try:
        fo = vmobject.get_fill_opacity()
        sw = vmobject.get_stroke_width(False)
        so = vmobject.get_stroke_opacity()
    except Exception:
        return _ORIG_STROKE(self, ctx, vmobject, background)
    ok = (fo > 0.05 and isinstance(sw, (int, float)) and isinstance(so, (int, float))
          and sw > 0 and so > 0)
    if not ok:
        return _ORIG_STROKE(self, ctx, vmobject, background)
    # soften outlines on filled shapes: edges come from light and shade
    vmobject.stroke_width = sw * 0.70
    vmobject.stroke_opacity = so * 0.40
    try:
        return _ORIG_STROKE(self, ctx, vmobject, background)
    finally:
        vmobject.stroke_width = sw
        vmobject.stroke_opacity = so


def install():
    """Patch the Cairo camera once with the 3D shading pass."""
    global _ORIG_FILL, _ORIG_STROKE
    if _ORIG_FILL is not None:
        return
    _ORIG_FILL = Camera.apply_fill
    _ORIG_STROKE = Camera.apply_stroke
    Camera.apply_fill = _shade_3d_fill
    Camera.apply_stroke = _shade_3d_stroke


def uninstall():
    """Restore the original Cairo camera methods."""
    global _ORIG_FILL, _ORIG_STROKE
    if _ORIG_FILL is None:
        return
    Camera.apply_fill = _ORIG_FILL
    Camera.apply_stroke = _ORIG_STROKE
    _ORIG_FILL = None
    _ORIG_STROKE = None
