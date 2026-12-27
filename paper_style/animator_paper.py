"""
paper_style/animator_paper.py - paper-cutout style renderer (second video).

Same scenes, elements, motion and narration as the main animator.py, but
styled like sample2.jpg: felt / paper collage on a painted sky-blue wooden
board.  The original animator.py is NOT modified in any way.

Renders a transparent foreground (qtrle .mov with alpha) and then composes
it over the painted board with a drop shadow and paper fibre texture (see
compose_paper.py + paper_assets.py).
"""

from manim import *
import json
import subprocess
import math
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

DEFAULT_CONFIG = str(_HERE / "config" / "paper.json")


def load_config(path=DEFAULT_CONFIG):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---- paper-cutout palette (sampled from sample2.jpg) ----
# red felt, mustard felt, olive green bark, cream/beige papers,
# terracotta skin, dark ink-brown edges, painted sky-blue wood board.
CREAM = "#E9E0CC"
PEACH = "#CE8862"
PEACH_2 = "#C27B56"
DARK = "#2A1D13"
CORAL = "#B22B2E"
MUSTARD = "#D6A93B"
TEAL = "#6C7C3B"
BLUE = "#3E6E9E"
GOLD = "#D6A93B"
GOLD_DARK = "#A87E24"
GREEN = "#477234"
BOARD_TAN = "#C8B38A"
SKIN = PEACH
SKIN_SHADOW = "#AD6B49"
CHEEK = "#C86A54"
LIGHT_CREAM = "#F2E9D6"
WALL_TEAL = "#3E96D2"
FLOOR_TEAL = "#2D7CB3"
WOOD = "#8A5A32"
WOOD_DARK = "#4E3520"
WHITE = "#F2EAD8"


def load_seconds(seconds_dir):
    beats = []
    d = Path(seconds_dir)
    if not d.exists():
        return beats
    for jfile in sorted(d.glob("second_*.json")):
        try:
            data = json.loads(jfile.read_text(encoding="utf-8"))
            data["_file_num"] = int(jfile.stem.split("_")[1])
            beats.append(data)
        except (ValueError, KeyError, json.JSONDecodeError):
            continue
    beats.sort(key=lambda x: x.get("_file_num", 0))
    return beats


def group_beats(seconds):
    groups = []
    for s in seconds:
        # Seconds 3-6: special heads-only fire faceoff scene.
        # Seconds 7-15: special no-character rules scene (three icons
        # on a chess-board background). Both ranges cut across beats
        # (second 3 is in F001, seconds 4-7 in F002, 8-11 in F003,
        # 12-15 in F004), so they must be split out of the beats here.
        n = s.get("_file_num", -1)
        if 3 <= n <= 6:
            key = "FACEOFF"
        elif 7 <= n <= 15:
            key = "RULES"
        elif 16 <= n <= 21:
            key = "COINFLIP"
        elif 22 <= n <= 37:
            key = "BLACKBOARD"
        elif 38 <= n <= 49:
            key = "GAMEBOARD"
        elif 50 <= n <= 58:
            key = "RIVALPATH"
        elif 59 <= n <= 66:
            key = "WINPRESS"
        elif 67 <= n <= 77:
            key = "CHANCESKILL"
        elif 78 <= n <= 85:
            key = "SELFMADE"
        elif 86 <= n <= 94:
            key = "BERKELEY"
        elif 95 <= n <= 107:
            key = "RESEARCH"
        elif 108 <= n <= 116:
            key = "EXPERIMENT"
        else:
            key = s["beat"]["id"]
        if groups and groups[-1]["id"] == key:
            groups[-1]["seconds"].append(s)
        else:
            groups.append({"id": key, "seconds": [s]})
    return groups


def frames_for_audio(audio_duration, fps, n):
    total = round(audio_duration * fps)
    base = total // n
    extra = total - base * n
    return [base + (1 if i < extra else 0) for i in range(n)]


def ease(t):
    t=max(0.0,min(1.0,float(t)))
    return t*t*(3-2*t)


def get_audio_duration(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True, check=True,
        )
        return float(out.stdout.strip())
    except (subprocess.SubprocessError, ValueError):
        return None


# ---- channel sampling: smooth values between second states ----
def sample_channel(secs, key):
    vals = []
    for s in secs:
        v = s.get("state", {}).get(key)
        vals.append(v)

    def f(t):
        i = int(min(t, len(vals) - 1))
        j = min(i + 1, len(vals) - 1)
        fr = t - i
        a, b = vals[i], vals[j]
        if a is None and b is None:
            return None
        if a is None:
            a = b
        if b is None:
            b = a
        if isinstance(a, dict):
            out = {}
            for k in a:
                va = a.get(k)
                vb = b.get(k) if isinstance(b, dict) else va
                if va is None:
                    va = vb
                if vb is None:
                    vb = va
                if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                    out[k] = va + (vb - va) * fr
                else:
                    out[k] = va
            return out
        if isinstance(a, list):
            out = []
            for i in range(len(a)):
                va = a[i]
                vb = b[i] if isinstance(b, list) and i < len(b) else va
                if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                    out.append(va + (vb - va) * fr)
                else:
                    out.append(va)
            return out
        return a + (b - a) * fr

    return f


# ---- character drawing (detailed, matching the reference sheet) ----
def _spiral(cx, cy, turns=2.4, steps=120, r0=0.03, r1=0.17):
    pts = []
    for i in range(steps):
        th = i / (steps - 1) * turns * 2 * math.pi
        r = r1 - (r1 - r0) * (i / (steps - 1))
        pts.append([cx + r * math.cos(th), cy + r * math.sin(th), 0])
    m = VMobject()
    m.set_points_smoothly(pts)
    return m


def make_observer(expression="neutral", pose="stand", scale=1.0):
    g = VGroup()
    s = scale
    outline = 3.2
    skin = PEACH

    # shadow
    shadow = Ellipse(width=1.9 * s, height=0.22 * s, fill_color=DARK,
                     fill_opacity=0.12, stroke_width=0).move_to([0, -2.78 * s, 0])

    # legs
    hip_l = (-0.22 * s, -0.95 * s)
    knee_l = (-0.28 * s, -1.75 * s)
    ankle_l = (-0.32 * s, -2.5 * s)
    leg_l = VGroup(
        Line([hip_l[0], hip_l[1], 0], [knee_l[0], knee_l[1], 0],
             color=DARK, stroke_width=13 * s),
        Line([knee_l[0], knee_l[1], 0], [ankle_l[0], ankle_l[1], 0],
             color=DARK, stroke_width=13 * s),
    )
    hip_r = (0.22 * s, -0.95 * s)
    knee_r = (0.28 * s, -1.75 * s)
    ankle_r = (0.32 * s, -2.5 * s)
    leg_r = VGroup(
        Line([hip_r[0], hip_r[1], 0], [knee_r[0], knee_r[1], 0],
             color=DARK, stroke_width=13 * s),
        Line([knee_r[0], knee_r[1], 0], [ankle_r[0], ankle_r[1], 0],
             color=DARK, stroke_width=13 * s),
    )
    # joints
    joint_l = Circle(radius=0.075 * s, fill_color=CORAL, fill_opacity=1,
                     stroke_color=DARK, stroke_width=2 * s).move_to([knee_l[0], knee_l[1], 0])
    joint_r = Circle(radius=0.075 * s, fill_color=MUSTARD, fill_opacity=1,
                     stroke_color=DARK, stroke_width=2 * s).move_to([knee_r[0], knee_r[1], 0])
    hip_jl = Circle(radius=0.07 * s, fill_color=CORAL, fill_opacity=1,
                    stroke_color=DARK, stroke_width=2 * s).move_to([hip_l[0], hip_l[1], 0])
    hip_jr = Circle(radius=0.07 * s, fill_color=MUSTARD, fill_opacity=1,
                    stroke_color=DARK, stroke_width=2 * s).move_to([hip_r[0], hip_r[1], 0])

    # shoes
    shoe_l = RoundedRectangle(corner_radius=0.06 * s, width=0.52 * s,
                              height=0.22 * s, fill_color=DARK,
                              fill_opacity=1, stroke_width=0).move_to(
        [ankle_l[0] + 0.05 * s, ankle_l[1] - 0.05 * s, 0])
    shoe_r = RoundedRectangle(corner_radius=0.06 * s, width=0.52 * s,
                              height=0.22 * s, fill_color=DARK,
                              fill_opacity=1, stroke_width=0).move_to(
        [ankle_r[0] - 0.05 * s, ankle_r[1] - 0.05 * s, 0])

    # shorts
    shorts = Polygon(
        [-0.45 * s, -0.52 * s, 0], [0.45 * s, -0.52 * s, 0],
        [0.40 * s, -0.95 * s, 0], [-0.40 * s, -0.95 * s, 0],
        fill_color=TEAL, fill_opacity=1, stroke_color=DARK, stroke_width=2.5 * s,
    )

    # torso / vest
    vest_l = Polygon(
        [-0.50 * s, 0.90 * s, 0], [-0.02 * s, 0.90 * s, 0],
        [-0.05 * s, -0.52 * s, 0], [-0.55 * s, -0.38 * s, 0],
        fill_color=CORAL, fill_opacity=1, stroke_color=DARK, stroke_width=2.5 * s,
    )
    vest_r = Polygon(
        [0.02 * s, 0.90 * s, 0], [0.50 * s, 0.90 * s, 0],
        [0.55 * s, -0.38 * s, 0], [0.05 * s, -0.52 * s, 0],
        fill_color=MUSTARD, fill_opacity=1, stroke_color=DARK, stroke_width=2.5 * s,
    )
    seam = Line([0, 0.90 * s, 0], [-0.01 * s, -0.52 * s, 0],
                color=DARK, stroke_width=2 * s)
    # buttons
    buttons = VGroup(*[
        Circle(radius=0.035 * s, fill_color=DARK, fill_opacity=1, stroke_width=0).move_to(
            [0.06 * s, (0.55 - i * 0.32) * s, 0]) for i in range(3)])
    # collar
    collar_l = Polygon([-0.18 * s, 0.90 * s, 0], [0, 1.02 * s, 0],
                       [-0.02 * s, 0.88 * s, 0],
                       fill_color=WHITE if False else "#FFF6E8", fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.5 * s)
    collar_r = Polygon([0.18 * s, 0.90 * s, 0], [0, 1.02 * s, 0],
                       [0.02 * s, 0.88 * s, 0],
                       fill_color="#FFF6E8", fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.5 * s)
    tie_knot = Polygon([0, 0.92 * s, 0], [-0.05 * s, 0.86 * s, 0],
                       [0, 0.80 * s, 0], [0.05 * s, 0.86 * s, 0],
                       fill_color=TEAL, fill_opacity=1, stroke_color=DARK,
                       stroke_width=1.5 * s)
    tie = Triangle(fill_color=TEAL, fill_opacity=1, stroke_color=DARK,
                   stroke_width=1.5 * s).scale(0.07 * s).move_to([0, 0.72 * s, 0])

    # neck
    neck = Rectangle(width=0.22 * s, height=0.18 * s, fill_color=skin,
                     fill_opacity=1, stroke_color=DARK, stroke_width=2 * s).move_to(
        [0, 0.98 * s, 0])

    # head
    head = Circle(radius=0.62 * s, fill_color=skin, fill_opacity=1,
                  stroke_color=DARK, stroke_width=outline * s).move_to([0, 1.52 * s, 0])
    ear_l = Circle(radius=0.14 * s, fill_color=skin, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.5 * s).move_to([-0.60 * s, 1.52 * s, 0])
    ear_r = Circle(radius=0.14 * s, fill_color=skin, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.5 * s).move_to([0.60 * s, 1.52 * s, 0])

    # eyebrows
    eb_l = Line([-0.34 * s, 1.80 * s, 0], [-0.12 * s, 1.84 * s, 0],
                color=DARK, stroke_width=5 * s)
    eb_r = Line([0.12 * s, 1.84 * s, 0], [0.34 * s, 1.80 * s, 0],
                color=DARK, stroke_width=3 * s)

    # glasses (round, thick, asymmetric lens size)
    gl = Circle(radius=0.22 * s, fill_color=WHITE, fill_opacity=1,
                stroke_color=DARK, stroke_width=5 * s).move_to([-0.24 * s, 1.56 * s, 0])
    gr = Circle(radius=0.18 * s, fill_color=WHITE, fill_opacity=1,
                stroke_color=DARK, stroke_width=5 * s).move_to([0.22 * s, 1.54 * s, 0])
    bridge = Line([-0.02 * s, 1.56 * s, 0], [0.04 * s, 1.56 * s, 0],
                  color=DARK, stroke_width=3 * s)
    temple_l = Line([-0.46 * s, 1.56 * s, 0], [-0.62 * s, 1.56 * s, 0],
                    color=DARK, stroke_width=3 * s)
    temple_r = Line([0.40 * s, 1.54 * s, 0], [0.62 * s, 1.54 * s, 0],
                    color=DARK, stroke_width=3 * s)
    # eyes inside lenses
    eye_l = Circle(radius=0.075 * s, fill_color=DARK, fill_opacity=1,
                   stroke_width=0).move_to([-0.24 * s, 1.56 * s, 0])
    eye_r = Circle(radius=0.065 * s, fill_color=DARK, fill_opacity=1,
                   stroke_width=0).move_to([0.22 * s, 1.54 * s, 0])
    glint_l = Circle(radius=0.018 * s, fill_color=WHITE, fill_opacity=1,
                     stroke_width=0).move_to([-0.22 * s, 1.58 * s, 0])
    glint_r = Circle(radius=0.014 * s, fill_color=WHITE, fill_opacity=1,
                     stroke_width=0).move_to([0.235 * s, 1.555 * s, 0])

    # nose (small triangle)
    nose = Polygon([0, 1.42 * s, 0], [-0.06 * s, 1.33 * s, 0],
                   [0.04 * s, 1.33 * s, 0],
                   fill_color=skin, fill_opacity=1, stroke_color=DARK,
                   stroke_width=2 * s)

    # mouth
    if expression == "happy":
        mouth = Arc(radius=0.14 * s, start_angle=PI, angle=-PI, color=DARK,
                    stroke_width=6 * s).move_to([0, 1.28 * s, 0])
    elif expression == "surprised":
        mouth = Circle(radius=0.06 * s, fill_color=DARK, fill_opacity=1,
                       stroke_width=0).move_to([0, 1.30 * s, 0])
    elif expression == "curious":
        mouth = Arc(radius=0.13 * s, start_angle=0, angle=PI, color=DARK,
                    stroke_width=6 * s).move_to([0, 1.27 * s, 0])
    else:
        mouth = Line([-0.12 * s, 1.30 * s, 0], [0.12 * s, 1.30 * s, 0],
                     color=DARK, stroke_width=6 * s)

    # hair curl spiral
    curl = _spiral(0.16 * s, 2.20 * s, turns=2.4, r1=0.17 * s, r0=0.03 * s)
    curl.set_color(DARK).set_stroke(width=6 * s)

    # arms (pose variants)
    shoulder_l = (-0.50 * s, 0.78 * s)
    if pose == "point":
        elbow_r = (0.95 * s, 0.55 * s)
        hand_r_pt = (1.35 * s, 0.85 * s)
    elif pose == "adjust":
        elbow_r = (0.78 * s, 1.05 * s)
        hand_r_pt = (0.50 * s, 1.50 * s)
    elif pose == "hold_up":
        elbow_r = (0.80 * s, 0.30 * s)
        hand_r_pt = (1.15 * s, 0.75 * s)
    else:
        elbow_r = (0.66 * s, 0.05 * s)
        hand_r_pt = (0.72 * s, -0.55 * s)
    elbow_l = (-0.66 * s, 0.05 * s)
    hand_l_pt = (-0.72 * s, -0.55 * s)

    arm_l = VGroup(
        Line([shoulder_l[0], shoulder_l[1], 0],
             [elbow_l[0], elbow_l[1], 0], color=DARK, stroke_width=13 * s),
        Line([elbow_l[0], elbow_l[1], 0],
             [hand_l_pt[0], hand_l_pt[1], 0], color=DARK, stroke_width=13 * s),
    )
    arm_r = VGroup(
        Line([0.50 * s, 0.78 * s, 0], [elbow_r[0], elbow_r[1], 0],
             color=DARK, stroke_width=13 * s),
        Line([elbow_r[0], elbow_r[1], 0], [hand_r_pt[0], hand_r_pt[1], 0],
             color=DARK, stroke_width=13 * s),
    )
    # hand shapes
    def hand(pt, skin_color=skin):
        h = VGroup()
        palm = Circle(radius=0.10 * s, fill_color=skin_color, fill_opacity=1,
                      stroke_color=DARK, stroke_width=2 * s).move_to([pt[0], pt[1], 0])
        h.add(palm)
        for k in range(3):
            f = RoundedRectangle(corner_radius=0.025 * s, width=0.09 * s,
                                 height=0.16 * s, fill_color=skin_color,
                                 fill_opacity=1, stroke_color=DARK,
                                 stroke_width=1.5 * s)
            f.move_to([pt[0] + (k - 1) * 0.07 * s, pt[1] - 0.18 * s, 0])
            h.add(f)
        return h

    hand_l = hand(hand_l_pt)
    hand_r = hand(hand_r_pt)
    # joints
    sh_l = Circle(radius=0.075 * s, fill_color=CORAL, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([shoulder_l[0], shoulder_l[1], 0])
    sh_r = Circle(radius=0.075 * s, fill_color=MUSTARD, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([0.50 * s, 0.78 * s, 0])
    el_l = Circle(radius=0.07 * s, fill_color=CORAL, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([elbow_l[0], elbow_l[1], 0])
    el_r = Circle(radius=0.07 * s, fill_color=MUSTARD, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([elbow_r[0], elbow_r[1], 0])


    # ---- extra detail (mid-century print style) ----
    detail = VGroup()
    for (ax, ay) in (ankle_l, ankle_r):
        detail.add(Rectangle(width=0.18*s, height=0.16*s, fill_color=MUSTARD, fill_opacity=1, stroke_color=DARK, stroke_width=1.2*s).move_to([ax, ay+0.12*s, 0]))
        detail.add(Line([ax-0.08*s, ay+0.15*s, 0],[ax+0.08*s, ay+0.15*s, 0], color=DARK, stroke_width=1.2*s))
    for (sx, sy) in ((ankle_l[0]+0.05*s, ankle_l[1]-0.05*s),(ankle_r[0]-0.05*s, ankle_r[1]-0.05*s)):
        detail.add(Arc(radius=0.10*s, start_angle=30*DEGREES, angle=90*DEGREES, color=WHITE, stroke_width=2*s, stroke_opacity=0.7).move_to([sx-0.08*s, sy+0.03*s, 0]))
    for px in (-0.30, 0.30):
        detail.add(Arc(radius=0.09*s, start_angle=180*DEGREES, angle=180*DEGREES, color=DARK, stroke_width=2*s).move_to([px*s, -0.62*s, 0]))
    detail.add(Line([-0.40*s,-0.88*s,0],[0.40*s,-0.88*s,0], color=DARK, stroke_width=1.5*s))
    for i in range(14):
        vx = (-0.38 + (i%4)*0.22)*s; vy = (0.72 - (i//4)*0.34)*s
        if abs(vx) > 0.06*s:
            detail.add(Circle(radius=0.022*s, fill_color="#FFF3D8", fill_opacity=0.75, stroke_width=0).move_to([vx, vy, 0]))
    for yy in (0.78, 0.45, 0.12):
        detail.add(Line([-0.44*s, yy*s, 0],[-0.08*s, yy*s, 0], color=DARK, stroke_width=1*s, stroke_opacity=0.35))
        detail.add(Line([0.08*s, yy*s, 0],[0.44*s, yy*s, 0], color=DARK, stroke_width=1*s, stroke_opacity=0.35))
    detail.add(Polygon([-0.34*s,0.18*s,0],[-0.12*s,0.18*s,0],[-0.13*s,0.02*s,0],[-0.33*s,0.02*s,0], fill_color="#E8B33C", fill_opacity=0.9, stroke_color=DARK, stroke_width=1.5*s))
    detail.add(Polygon([0.12*s,0.18*s,0],[0.34*s,0.18*s,0],[0.33*s,0.02*s,0],[0.13*s,0.02*s,0], fill_color="#E0493A", fill_opacity=0.9, stroke_color=DARK, stroke_width=1.5*s))
    for cx in (-0.34, 0.34):
        detail.add(Ellipse(width=0.20*s, height=0.11*s, fill_color=CHEEK, fill_opacity=0.45, stroke_width=0).move_to([cx*s, 1.36*s, 0]))
    detail.add(Circle(radius=0.055*s, fill_color=SKIN_SHADOW, fill_opacity=1, stroke_color=DARK, stroke_width=1*s).move_to([-0.60*s,1.52*s,0]))
    detail.add(Circle(radius=0.055*s, fill_color=SKIN_SHADOW, fill_opacity=1, stroke_color=DARK, stroke_width=1*s).move_to([0.60*s,1.52*s,0]))
    detail.add(Arc(radius=0.20*s, start_angle=200*DEGREES, angle=140*DEGREES, color=DARK, stroke_width=1.5*s, stroke_opacity=0.5).move_to([0,1.18*s,0]))
    detail.add(Line([-0.32*s,1.64*s,0],[-0.16*s,1.48*s,0], color=WHITE, stroke_width=3*s, stroke_opacity=0.85))
    detail.add(Line([0.16*s,1.62*s,0],[0.28*s,1.48*s,0], color=WHITE, stroke_width=2.5*s, stroke_opacity=0.85))
    detail.add(Arc(radius=0.07*s, start_angle=-40*DEGREES, angle=110*DEGREES, color=DARK, stroke_width=1.5*s).move_to([-0.03*s,1.36*s,0]))
    detail.add(Arc(radius=0.07*s, start_angle=70*DEGREES, angle=110*DEGREES, color=DARK, stroke_width=1.5*s).move_to([0.03*s,1.36*s,0]))
    detail.add(Line([-0.30*s,2.02*s,0],[-0.18*s,2.10*s,0], color=DARK, stroke_width=2*s))
    detail.add(Line([0.30*s,2.00*s,0],[0.40*s,2.06*s,0], color=DARK, stroke_width=2*s))
    detail.add(Line([0.05*s,2.10*s,0],[0.12*s,2.16*s,0], color=DARK, stroke_width=2*s))
    detail.add(Circle(radius=0.11*s, fill_color=CORAL, fill_opacity=1, stroke_color=DARK, stroke_width=2*s).move_to([shoulder_l[0],shoulder_l[1],0]))
    detail.add(Circle(radius=0.11*s, fill_color=MUSTARD, fill_opacity=1, stroke_color=DARK, stroke_width=2*s).move_to([0.50*s,0.78*s,0]))

    head_group = VGroup(head, ear_l, ear_r, eb_l, eb_r, gl, gr, bridge, temple_l, temple_r,
                        eye_l, eye_r, glint_l, glint_r, nose, mouth, curl)
    # split face detail (cheeks, lens shine, chin) into head too: they are built before g.add
    g._head_group = head_group
    g._arm_r_group = VGroup(arm_r, hand_r, el_r)
    g._arm_l_group = VGroup(arm_l, hand_l, el_l)
    g._eye_group = VGroup(eye_l, eye_r, glint_l, glint_r)
    g._leg_l = leg_l; g._leg_r = leg_r
    g.add(shadow, leg_l, leg_r, joint_l, joint_r, hip_jl, hip_jr, shoe_l, shoe_r,
          shorts, vest_l, vest_r, seam, buttons, collar_l, collar_r, tie_knot, tie,
          neck, head_group,
          g._arm_l_group, g._arm_r_group, sh_l, sh_r, detail)
    # NOTE: detail contains face detail (cheeks/shine) drawn on top of whole char;
    # head tilt rotates head_group only, detail face bits stay - small angles only (<=5deg)
    return g


def make_rival(expression="neutral", scale=1.0):
    g = VGroup()
    s = scale
    skin = PEACH_2
    shadow = Ellipse(width=1.9 * s, height=0.22 * s, fill_color=DARK,
                     fill_opacity=0.12, stroke_width=0).move_to([0, -2.78 * s, 0])
    # legs
    leg_l = Line([-0.22 * s, -0.95 * s, 0], [-0.32 * s, -2.5 * s, 0],
                 color=DARK, stroke_width=13 * s)
    leg_r = Line([0.22 * s, -0.95 * s, 0], [0.32 * s, -2.5 * s, 0],
                 color=DARK, stroke_width=13 * s)
    shoe_l = RoundedRectangle(corner_radius=0.06 * s, width=0.52 * s,
                              height=0.22 * s, fill_color=DARK, fill_opacity=1,
                              stroke_width=0).move_to([-0.32 * s, -2.62 * s, 0])
    shoe_r = shoe_l.copy().move_to([0.32 * s, -2.62 * s, 0])
    shorts = Polygon([-0.45 * s, -0.52 * s, 0], [0.45 * s, -0.52 * s, 0],
                     [0.40 * s, -0.95 * s, 0], [-0.40 * s, -0.95 * s, 0],
                     fill_color=DARK, fill_opacity=1, stroke_color=DARK,
                     stroke_width=2 * s)
    shirt = Rectangle(width=1.0 * s, height=1.0 * s, fill_color=BLUE,
                      fill_opacity=1, stroke_color=DARK, stroke_width=2.5 * s).move_to(
        [0, 0.38 * s, 0])
    collar = Rectangle(width=1.02 * s, height=0.14 * s, fill_color="#FFF6E8",
                       fill_opacity=1, stroke_color=DARK, stroke_width=1.5 * s).move_to(
        [0, 0.90 * s, 0])
    # arms
    arm_l = Line([-0.50 * s, 0.78 * s, 0], [-0.72 * s, -0.55 * s, 0],
                 color=BLUE, stroke_width=13 * s)
    arm_r = Line([0.50 * s, 0.78 * s, 0], [0.72 * s, -0.55 * s, 0],
                 color=BLUE, stroke_width=13 * s)
    hand_l = Circle(radius=0.10 * s, fill_color=skin, fill_opacity=1,
                    stroke_color=DARK, stroke_width=2 * s).move_to(
        [-0.72 * s, -0.55 * s, 0])
    hand_r = hand_l.copy().move_to([0.72 * s, -0.55 * s, 0])
    # head
    head = Circle(radius=0.62 * s, fill_color=skin, fill_opacity=1,
                  stroke_color=DARK, stroke_width=3.2 * s).move_to([0, 1.52 * s, 0])
    ear_l = Circle(radius=0.14 * s, fill_color=skin, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.5 * s).move_to([-0.60 * s, 1.52 * s, 0])
    ear_r = Circle(radius=0.14 * s, fill_color=skin, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.5 * s).move_to([0.60 * s, 1.52 * s, 0])
    # joint circles (same kind as the observer, rival colors)
    sh_l = Circle(radius=0.075 * s, fill_color=BLUE, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([-0.50 * s, 0.78 * s, 0])
    sh_r = Circle(radius=0.075 * s, fill_color=MUSTARD, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([0.50 * s, 0.78 * s, 0])
    knee_l = Circle(radius=0.075 * s, fill_color=BLUE, fill_opacity=1,
                    stroke_color=DARK, stroke_width=2 * s).move_to([-0.27 * s, -1.72 * s, 0])
    knee_r = Circle(radius=0.075 * s, fill_color=MUSTARD, fill_opacity=1,
                    stroke_color=DARK, stroke_width=2 * s).move_to([0.27 * s, -1.72 * s, 0])
    hair = Arc(radius=0.60 * s, start_angle=20 * DEGREES, angle=140 * DEGREES,
               color=DARK, stroke_width=6 * s).move_to([0, 1.70 * s, 0])
    eb_l = Line([-0.32 * s, 1.78 * s, 0], [-0.12 * s, 1.82 * s, 0],
                color=DARK, stroke_width=5 * s)
    eb_r = Line([0.12 * s, 1.82 * s, 0], [0.32 * s, 1.78 * s, 0],
                color=DARK, stroke_width=3 * s)
    eye_l = Circle(radius=0.075 * s, fill_color=DARK, fill_opacity=1,
                   stroke_width=0).move_to([-0.20 * s, 1.58 * s, 0])
    eye_r = Circle(radius=0.075 * s, fill_color=DARK, fill_opacity=1,
                   stroke_width=0).move_to([0.20 * s, 1.58 * s, 0])
    nose = Line([0, 1.48 * s, 0], [0.07 * s, 1.40 * s, 0], color=DARK,
                stroke_width=5 * s)
    if expression == "surprised":
        mouth = Circle(radius=0.06 * s, fill_color=DARK, fill_opacity=1,
                       stroke_width=0).move_to([0, 1.32 * s, 0])
    elif expression == "happy":
        mouth = Arc(radius=0.14 * s, start_angle=PI, angle=-PI, color=DARK,
                    stroke_width=6 * s).move_to([0, 1.28 * s, 0])
    else:
        mouth = Line([-0.13 * s, 1.32 * s, 0], [0.13 * s, 1.32 * s, 0],
                     color=DARK, stroke_width=6 * s)

    detail = VGroup()
    for (ax, ay) in ((-0.32*s,-2.5*s),(0.32*s,-2.5*s)):
        detail.add(Rectangle(width=0.18*s, height=0.16*s, fill_color=BLUE, fill_opacity=1, stroke_color=DARK, stroke_width=1.2*s).move_to([ax, ay+0.12*s, 0]))
    for (sx, sy) in ((-0.32*s,-2.62*s),(0.32*s,-2.62*s)):
        detail.add(Arc(radius=0.10*s, start_angle=30*DEGREES, angle=90*DEGREES, color=WHITE, stroke_width=2*s, stroke_opacity=0.7).move_to([sx-0.08*s, sy+0.03*s, 0]))
    # patterned shirt (paisley-like dots + diagonal stripes)
    for i in range(18):
        vx = (-0.40 + (i%5)*0.20)*s; vy = (0.72 - (i//5)*0.30)*s
        detail.add(Circle(radius=0.028*s, fill_color="#F3C969" if i%2 else "#FFF3D8", fill_opacity=0.85, stroke_width=0).move_to([vx, vy, 0]))
    for yy in (0.60, 0.30, 0.0):
        detail.add(Line([-0.48*s, yy*s, 0],[-0.25*s, (yy+0.18)*s, 0], color=DARK, stroke_width=1.2*s, stroke_opacity=0.35))
        detail.add(Line([0.25*s, (yy+0.18)*s, 0],[0.48*s, yy*s, 0], color=DARK, stroke_width=1.2*s, stroke_opacity=0.35))
    for i in range(3):
        detail.add(Circle(radius=0.03*s, fill_color=DARK, fill_opacity=1, stroke_width=0).move_to([0.20*s,(0.55-i*0.35)*s,0]))
    detail.add(Polygon([-0.16*s,0.90*s,0],[0,0.74*s,0],[0.16*s,0.90*s,0], fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK, stroke_width=1.5*s))
    for cx in (-0.34, 0.34):
        detail.add(Ellipse(width=0.20*s, height=0.11*s, fill_color=CHEEK, fill_opacity=0.40, stroke_width=0).move_to([cx*s, 1.38*s, 0]))
    detail.add(Circle(radius=0.055*s, fill_color=SKIN_SHADOW, fill_opacity=1, stroke_color=DARK, stroke_width=1*s).move_to([-0.60*s,1.52*s,0]))
    detail.add(Circle(radius=0.055*s, fill_color=SKIN_SHADOW, fill_opacity=1, stroke_color=DARK, stroke_width=1*s).move_to([0.60*s,1.52*s,0]))
    detail.add(Arc(radius=0.20*s, start_angle=200*DEGREES, angle=140*DEGREES, color=DARK, stroke_width=1.5*s, stroke_opacity=0.5).move_to([0,1.20*s,0]))
    for (hx, hy, hx2, hy2) in ((-0.30,2.05,-0.18,2.13),(0.0,2.12,0.08,2.18),(0.30,2.03,0.40,2.09)):
        detail.add(Line([hx*s,hy*s,0],[hx2*s,hy2*s,0], color=DARK, stroke_width=2*s))
    # necktie-like stripe + cuffs
    detail.add(Line([0,0.82*s,0],[0,0.20*s,0], color=MUSTARD, stroke_width=5*s))
    detail.add(Circle(radius=0.11*s, fill_color=BLUE, fill_opacity=1, stroke_color=DARK, stroke_width=2*s).move_to([-0.50*s,0.78*s,0]))
    detail.add(Circle(radius=0.11*s, fill_color=BLUE, fill_opacity=1, stroke_color=DARK, stroke_width=2*s).move_to([0.50*s,0.78*s,0]))
    # rival eye glints
    detail.add(Circle(radius=0.02*s, fill_color=WHITE, fill_opacity=1, stroke_width=0).move_to([-0.185*s,1.60*s,0]))
    detail.add(Circle(radius=0.02*s, fill_color=WHITE, fill_opacity=1, stroke_width=0).move_to([0.215*s,1.60*s,0]))

    head_group = VGroup(head, ear_l, ear_r, hair, eb_l, eb_r, eye_l, eye_r, nose, mouth)
    g._head_group = head_group
    g._arm_l_group = VGroup(arm_l, hand_l)
    g._arm_r_group = VGroup(arm_r, hand_r)
    g._eye_group = VGroup(eye_l, eye_r)
    g._leg_l = leg_l; g._leg_r = leg_r
    g.add(shadow, leg_l, leg_r, shoe_l, shoe_r, knee_l, knee_r, shorts, shirt, collar,
          g._arm_l_group, g._arm_r_group, sh_l, sh_r, head_group, detail)
    return g
# ---- third character: the coin flipper (seconds 16-21 only) ----
# Same drawing quality as observer/rival: outline, skin, ears, brows,
# eyes with glints, nose, mouth, cheeks, joint circles, shoe shine.
# He differs only in look: brown skin, green jacket, flat cap, moustache.
def make_flipper(expression="neutral", scale=1.0):
    g = VGroup()
    s = scale
    skin = "#C98A5B"
    green = "#3E7D4C"
    green_dark = "#2F5D3A"
    shadow = Ellipse(width=1.9 * s, height=0.22 * s, fill_color=DARK,
                     fill_opacity=0.12, stroke_width=0).move_to([0, -2.78 * s, 0])
    leg_l = VGroup(
        Line([-0.22 * s, -0.95 * s, 0], [-0.28 * s, -1.72 * s, 0],
             color=DARK, stroke_width=13 * s),
        Line([-0.28 * s, -1.72 * s, 0], [-0.32 * s, -2.5 * s, 0],
             color=DARK, stroke_width=13 * s),
    )
    leg_r = VGroup(
        Line([0.22 * s, -0.95 * s, 0], [0.28 * s, -1.72 * s, 0],
             color=DARK, stroke_width=13 * s),
        Line([0.28 * s, -1.72 * s, 0], [0.32 * s, -2.5 * s, 0],
             color=DARK, stroke_width=13 * s),
    )
    shoe_l = RoundedRectangle(corner_radius=0.06 * s, width=0.52 * s,
                              height=0.22 * s, fill_color=DARK,
                              fill_opacity=1, stroke_width=0).move_to([-0.27 * s, -2.55 * s, 0])
    shoe_r = shoe_l.copy().move_to([0.37 * s, -2.55 * s, 0])
    shorts = Polygon([-0.45 * s, -0.52 * s, 0], [0.45 * s, -0.52 * s, 0],
                     [0.40 * s, -0.95 * s, 0], [-0.40 * s, -0.95 * s, 0],
                     fill_color=DARK, fill_opacity=1, stroke_color=DARK,
                     stroke_width=2 * s)
    jacket = Polygon([-0.52 * s, 0.90 * s, 0], [0.52 * s, 0.90 * s, 0],
                     [0.48 * s, -0.55 * s, 0], [-0.48 * s, -0.55 * s, 0],
                     fill_color=green, fill_opacity=1, stroke_color=DARK,
                     stroke_width=2.5 * s)
    shirt = Polygon([-0.20 * s, 0.90 * s, 0], [0.20 * s, 0.90 * s, 0],
                    [0.16 * s, -0.40 * s, 0], [-0.16 * s, -0.40 * s, 0],
                    fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK,
                    stroke_width=1.5 * s)
    collar = Polygon([-0.18 * s, 0.90 * s, 0], [0, 0.74 * s, 0], [0.18 * s, 0.90 * s, 0],
                     fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK,
                     stroke_width=1.5 * s)
    buttons = VGroup(*[
        Circle(radius=0.035 * s, fill_color="#FFF6E8", fill_opacity=1,
               stroke_width=0).move_to([
                   (-0.30 if i % 2 == 0 else 0.30) * s, (0.55 - i * 0.30) * s, 0])
        for i in range(3)])
    neck = Rectangle(width=0.22 * s, height=0.18 * s, fill_color=skin,
                     fill_opacity=1, stroke_color=DARK, stroke_width=2 * s).move_to([0, 0.98 * s, 0])
    head = Circle(radius=0.62 * s, fill_color=skin, fill_opacity=1,
                  stroke_color=DARK, stroke_width=3.2 * s).move_to([0, 1.52 * s, 0])
    ear_l = Circle(radius=0.14 * s, fill_color=skin, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.5 * s).move_to([-0.60 * s, 1.52 * s, 0])
    ear_r = ear_l.copy().move_to([0.60 * s, 1.52 * s, 0])
    # flat cap on top of the head
    cap = Polygon([-0.58 * s, 1.98 * s, 0], [0.42 * s, 2.12 * s, 0],
                  [0.66 * s, 2.02 * s, 0], [0.30 * s, 1.88 * s, 0],
                  [-0.48 * s, 1.92 * s, 0],
                  fill_color=DARK, fill_opacity=1, stroke_color=DARK,
                  stroke_width=2 * s)
    brim = Line([0.30 * s, 1.95 * s, 0], [0.78 * s, 1.90 * s, 0],
                color=DARK, stroke_width=7 * s)
    cap_btn = Circle(radius=0.07 * s, fill_color=MUSTARD, fill_opacity=1,
                     stroke_color=DARK, stroke_width=1.5 * s).move_to([-0.05 * s, 2.08 * s, 0])
    eb_l = Line([-0.34 * s, 1.80 * s, 0], [-0.12 * s, 1.84 * s, 0],
                color=DARK, stroke_width=5 * s)
    eb_r = Line([0.12 * s, 1.84 * s, 0], [0.34 * s, 1.80 * s, 0],
                color=DARK, stroke_width=3 * s)
    eye_l = Circle(radius=0.075 * s, fill_color=DARK, fill_opacity=1,
                   stroke_width=0).move_to([-0.24 * s, 1.56 * s, 0])
    eye_r = eye_l.copy().move_to([0.22 * s, 1.56 * s, 0])
    glint_l = Circle(radius=0.018 * s, fill_color=WHITE, fill_opacity=1,
                     stroke_width=0).move_to([-0.22 * s, 1.58 * s, 0])
    glint_r = glint_l.copy().move_to([0.24 * s, 1.58 * s, 0])
    nose = Polygon([0, 1.42 * s, 0], [-0.06 * s, 1.33 * s, 0],
                   [0.04 * s, 1.33 * s, 0],
                   fill_color=skin, fill_opacity=1, stroke_color=DARK,
                   stroke_width=2 * s)
    # moustache under the nose
    mo_l = Arc(radius=0.13 * s, start_angle=180 * DEGREES, angle=70 * DEGREES,
               color=DARK, stroke_width=7 * s).move_to([-0.13 * s, 1.27 * s, 0])
    mo_r = Arc(radius=0.13 * s, start_angle=290 * DEGREES, angle=70 * DEGREES,
               color=DARK, stroke_width=7 * s).move_to([0.13 * s, 1.27 * s, 0])
    if expression == "happy":
        mouth = Arc(radius=0.12 * s, start_angle=PI, angle=-PI, color=DARK,
                    stroke_width=6 * s).move_to([0, 1.22 * s, 0])
    elif expression == "surprised":
        mouth = Circle(radius=0.055 * s, fill_color=DARK, fill_opacity=1,
                       stroke_width=0).move_to([0, 1.24 * s, 0])
    else:
        mouth = Line([-0.11 * s, 1.24 * s, 0], [0.11 * s, 1.24 * s, 0],
                     color=DARK, stroke_width=6 * s)
    cheek_l = Ellipse(width=0.20 * s, height=0.11 * s, fill_color=CHEEK,
                      fill_opacity=0.45, stroke_width=0).move_to([-0.34 * s, 1.36 * s, 0])
    cheek_r = cheek_l.copy().move_to([0.34 * s, 1.36 * s, 0])
    # arms: right arm starts pointing up (hold_up pose in make_observer)
    shoulder_l = (-0.50 * s, 0.78 * s)
    shoulder_r = (0.50 * s, 0.78 * s)
    elbow_r = (0.80 * s, 0.30 * s)
    hand_r_pt = (1.15 * s, 0.75 * s)
    elbow_l = (-0.66 * s, 0.05 * s)
    hand_l_pt = (-0.72 * s, -0.55 * s)
    def _arm(sh, el, hp):
        return VGroup(
            Line([sh[0], sh[1], 0], [el[0], el[1], 0], color=green_dark, stroke_width=13 * s),
            Line([el[0], el[1], 0], [hp[0], hp[1], 0], color=DARK, stroke_width=13 * s),
        )
    def _hand(pt):
        h = VGroup()
        h.add(Circle(radius=0.10 * s, fill_color=skin, fill_opacity=1,
                     stroke_color=DARK, stroke_width=2 * s).move_to([pt[0], pt[1], 0]))
        for k in range(3):
            f = RoundedRectangle(corner_radius=0.025 * s, width=0.09 * s,
                                 height=0.16 * s, fill_color=skin,
                                 fill_opacity=1, stroke_color=DARK,
                                 stroke_width=1.5 * s)
            f.move_to([pt[0] + (k - 1) * 0.07 * s, pt[1] - 0.18 * s, 0])
            h.add(f)
        return h
    arm_r_grp = VGroup(_arm(shoulder_r, elbow_r, hand_r_pt), _hand(hand_r_pt))
    arm_l_grp = VGroup(_arm(shoulder_l, elbow_l, hand_l_pt), _hand(hand_l_pt))
    sh_l = Circle(radius=0.11 * s, fill_color=green, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([shoulder_l[0], shoulder_l[1], 0])
    sh_r = Circle(radius=0.11 * s, fill_color=green, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([shoulder_r[0], shoulder_r[1], 0])
    el_l = Circle(radius=0.07 * s, fill_color=MUSTARD, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([elbow_l[0], elbow_l[1], 0])
    el_r = Circle(radius=0.07 * s, fill_color=MUSTARD, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2 * s).move_to([elbow_r[0], elbow_r[1], 0])
    knee_l = Circle(radius=0.075 * s, fill_color=green, fill_opacity=1,
                    stroke_color=DARK, stroke_width=2 * s).move_to([-0.28 * s, -1.72 * s, 0])
    knee_r = Circle(radius=0.075 * s, fill_color=green, fill_opacity=1,
                    stroke_color=DARK, stroke_width=2 * s).move_to([0.28 * s, -1.72 * s, 0])
    detail = VGroup()
    for (ax, ay) in (hand_r_pt, hand_l_pt):
        detail.add(Circle(radius=0.14 * s, fill_color="#FFF6E8", fill_opacity=1,
                          stroke_color=DARK, stroke_width=1.5 * s).move_to([ax, ay + 0.22 * s, 0]))
    for (sx, sy) in ((-0.27 * s, -2.55 * s), (0.37 * s, -2.55 * s)):
        detail.add(Arc(radius=0.10 * s, start_angle=30 * DEGREES, angle=90 * DEGREES,
                       color=WHITE, stroke_width=2 * s, stroke_opacity=0.7).move_to([sx - 0.08 * s, sy + 0.03 * s, 0]))
    for i in range(10):
        vx = (-0.36 + (i % 4) * 0.24) * s; vy = (0.70 - (i // 4) * 0.34) * s
        if abs(vx) > 0.24 * s:
            detail.add(Circle(radius=0.022 * s, fill_color="#DFF0D8", fill_opacity=0.8,
                              stroke_width=0).move_to([vx, vy, 0]))
    head_group = VGroup(head, ear_l, ear_r, cap, brim, cap_btn, eb_l, eb_r,
                        eye_l, eye_r, glint_l, glint_r, nose, mo_l, mo_r, mouth,
                        cheek_l, cheek_r)
    g._head_group = head_group
    g._arm_r_group = arm_r_grp
    g._arm_l_group = arm_l_grp
    g._eye_group = VGroup(eye_l, eye_r, glint_l, glint_r)
    g.add(shadow, leg_l, leg_r, knee_l, knee_r, shoe_l, shoe_r, shorts,
          jacket, shirt, collar, buttons, neck,
          arm_l_grp, arm_r_grp, sh_l, sh_r, el_l, el_r, head_group, detail)
    return g


# ---- COINFLIP scene: seconds 16-21, third character alone flips a coin ----
# t = tracker value 0..6 (one unit per second file).
#   t 0.0-2.0  hold: coin (heads) rests in the raised right hand
#   t 2.0-2.4  flick: wrist snaps, coin leaves the thumb
#   t 2.0-4.8  flight: coin rises, spins (4 flips), falls back down
#   t 4.8-5.45 catch/show: coin lands flat in the palm, heads up
#   t 5.45-6.0 turn: wrist turns the coin in the palm, tails up
# JSON state.coinflip["phase"] per second drives which labels show;
# the smooth motion itself is computed from t so it never jumps.
def make_coinflip_scene(seconds, tracker, cfg):
    g = VGroup()
    board = make_board(0.82).move_to([0, -1.45, 0])
    g.add(board)
    flipper = make_flipper("neutral", scale=0.72)
    FX, FY = -0.4, -0.85
    flipper.move_to([FX, FY, 0])
    g.add(flipper)
    # flying coin: heads group + tails group on the same spot.
    # The updater changes the face by turn angle (cos sign).
    coin_h = make_coin(0.34, "heads")
    coin_t = make_coin(0.34, "tails")
    coin = VGroup(coin_h, coin_t).move_to([1.0, 0.4, 0])
    coin_base_w = coin.width
    trails = VGroup(
        Arc(radius=0.45, start_angle=-95 * DEGREES, angle=75 * DEGREES,
            color=TEAL, stroke_width=3, stroke_opacity=0.55).move_to([0, 1.2, 0]),
        Arc(radius=0.68, start_angle=-95 * DEGREES, angle=75 * DEGREES,
            color=TEAL, stroke_width=2, stroke_opacity=0.4).move_to([0, 1.2, 0]),
    )
    heads_lbl = Text("HEADS", font_size=30, color=DARK, weight=BOLD)
    tails_lbl = Text("TAILS", font_size=30, color=DARK, weight=BOLD)
    g.add(trails, coin, heads_lbl, tails_lbl)
    # shoulder pivot and hand tip in world coords (scale 0.72)
    piv = np.array([FX + 0.50 * 0.72, FY + 0.78 * 0.72, 0])
    hand_tip0 = np.array([FX + 1.15 * 0.72, FY + 0.75 * 0.72, 0])
    hand_rel = hand_tip0 - piv
    st = {"arm_r": 0.0, "arm_l": 0.0, "head": 0.0, "ang": 0.0}
    def _seg(t, a, b, va, vb):
        if t <= a:
            return va
        if t >= b:
            return vb
        return va + (vb - va) * ease((t - a) / (b - a))
    def coinflip_upd(m):
        t = float(tracker.get_value())
        bob = 0.018 * math.sin(t * 2 * math.pi)
        flipper.move_to([FX, FY + bob, 0])
        # right arm: raise to hold, snap up at flick, follow, palm up to catch
        arm_r = _seg(t, 0.0, 1.2, 0.0, 18.0)
        arm_r = _seg(t, 1.8, 2.35, arm_r, -42.0)
        arm_r = _seg(t, 2.35, 3.2, arm_r, -18.0)
        arm_r = _seg(t, 4.0, 4.8, arm_r, 20.0)
        arm_r = _seg(t, 4.8, 5.2, arm_r, 10.0)
        d = arm_r - st["arm_r"]
        if abs(d) > 1e-9:
            flipper._arm_r_group.rotate(d * DEGREES, about_point=piv + UP * bob)
            st["arm_r"] = arm_r
        # left arm: gentle counter swing for a natural look
        arm_l = 6.0 * math.sin(t * 2 * math.pi * 0.5 + 1.0)
        d = arm_l - st["arm_l"]
        if abs(d) > 1e-9:
            piv_l = np.array([FX - 0.50 * 0.72, FY + bob + 0.78 * 0.72, 0])
            flipper._arm_l_group.rotate(d * DEGREES, about_point=piv_l)
            st["arm_l"] = arm_l
        # head follows the coin: level, then up, then down to the palm
        head_tilt = _seg(t, 1.8, 2.8, 0.0, -10.0)
        head_tilt = _seg(t, 4.0, 5.0, head_tilt, 4.0)
        d = head_tilt - st["head"]
        if abs(d) > 1e-9:
            hp = np.array([FX, FY + bob + 0.98 * 0.72, 0])
            flipper._head_group.rotate(d * DEGREES, about_point=hp)
            st["head"] = head_tilt
        # hand tip follows the arm rotation (natural hand movement)
        ang_rad = arm_r * DEGREES
        cos_a, sin_a = math.cos(ang_rad), math.sin(ang_rad)
        tip_rel = np.array([hand_rel[0] * cos_a - hand_rel[1] * sin_a,
                            hand_rel[0] * sin_a + hand_rel[1] * cos_a, 0.0])
        tip = (piv + UP * bob) + tip_rel
        # coin path: rest on palm, then fly up and spin, then land on palm
        rest = tip + np.array([0.0, 0.30, 0.0])
        cxp, cyp = float(rest[0]), float(rest[1])
        launch = rest.copy()
        if t > 2.0 and t < 4.6:
            u = (t - 2.0) / 2.6
            peak_y = max(2.10, float(launch[1]) + 1.15)
            cyp = float(launch[1]) + (peak_y - float(launch[1])) * (math.sin(math.pi * u) ** 1.1)
            cxp = float(launch[0]) + 0.05 * math.sin(math.pi * u)
        elif t >= 4.6:
            cxp, cyp = float(rest[0]), float(rest[1])
        # spin: still in hand, fast in flight, one slow turn in the palm to show tails
        if t <= 2.0:
            ang = 0.0
        elif t < 4.6:
            ang = 4.0 * (t - 2.0) / 2.6
        elif t <= 5.2:
            ang = 4.0
        else:
            ang = 4.0 + 0.5 * min(1.0, (t - 5.2) / 0.8)
        in_flight = (2.0 < t < 4.6)
        # face: heads at start, alternate in flight, heads on catch, tails after turn
        if t <= 5.2:
            show_heads = math.cos(ang * 2 * math.pi) >= 0
        else:
            show_heads = math.cos(ang * 2 * math.pi) >= 0
        squash = max(0.18, abs(math.cos(ang * 2 * math.pi))) if (in_flight or t > 5.2) else 1.0
        coin.set_opacity(1.0)
        coin.move_to([cxp, cyp, 0])
        coin.scale_to_fit_width(max(0.05, coin_base_w * (1.25 if in_flight else 1.35)))
        coin.stretch_to_fit_width(max(0.05, coin.width * squash))
        delta = (ang - st["ang"]) * 360.0
        if abs(delta) > 1e-9:
            coin.rotate(delta * DEGREES, about_point=coin.get_center())
            st["ang"] = ang
        coin_h.set_opacity(1.0 if show_heads else 0.0)
        coin_t.set_opacity(0.0 if show_heads else 1.0)
        # spin trails only while the coin flies
        for tr in trails:
            tr.set_opacity(0.55 if in_flight else 0.0)
            tr.move_to([cxp, cyp, 0])
        # labels follow the coin only in the final show on the hand
        heads_lbl.move_to([cxp, cyp - 0.55, 0])
        tails_lbl.move_to([cxp, cyp - 0.55, 0])
        heads_lbl.set_opacity(1.0 if (4.6 <= t <= 5.2 and show_heads) else 0.0)
        tails_lbl.set_opacity(1.0 if (t > 5.6 and (not show_heads)) else 0.0)
    g.add_updater(coinflip_upd)
    return g


# ---- prop helpers ----
def make_board(scale=0.82):
    w, h = 4.4, 3.1
    outer = RoundedRectangle(corner_radius=0.12, width=w, height=h,
                             fill_color=BOARD_TAN, fill_opacity=1,
                             stroke_color=DARK, stroke_width=4)
    wood_edge = RoundedRectangle(corner_radius=0.12, width=w+0.12, height=h+0.12,
                             fill_color="#A67C4E", fill_opacity=1,
                             stroke_color=DARK, stroke_width=2).move_to([0,0,0])
    inner = RoundedRectangle(corner_radius=0.08, width=w - 0.3, height=h - 0.3,
                             fill_color=BOARD_TAN, fill_opacity=1,
                             stroke_color=DARK, stroke_width=1.5, stroke_opacity=0.4)
    inner.move_to(outer.get_center())
    lines = VGroup()
    for i in range(1, 7):
        x = -w / 2 + i * w / 7
        lines.add(Line([x, -h / 2 + 0.15, 0], [x, h / 2 - 0.15, 0],
                       stroke_color=DARK, stroke_width=1, stroke_opacity=0.3))
    for j in range(1, 5):
        y = -h / 2 + j * h / 5
        lines.add(Line([-w / 2 + 0.15, y, 0], [w / 2 - 0.15, y, 0],
                       stroke_color=DARK, stroke_width=1, stroke_opacity=0.3))
    # corner tiles
    ct = VGroup()
    corner = [(-w / 2 + 0.22, -h / 2 + 0.22, CORAL),
              (w / 2 - 0.22, -h / 2 + 0.22, MUSTARD),
              (-w / 2 + 0.22, h / 2 - 0.22, TEAL),
              (w / 2 - 0.22, h / 2 - 0.22, BLUE)]
    for x, y, c in corner:
        sq = Square(side_length=0.42, fill_color=c, fill_opacity=1,
                    stroke_color=DARK, stroke_width=1.5).move_to([x, y, 0])
        ct.add(sq)
    go = Square(side_length=0.40, fill_color=CORAL, fill_opacity=1,
                stroke_color=DARK, stroke_width=1.5).move_to(
        [w / 2 - 0.20, -h / 2 + 0.20, 0])
    go_txt = Text("GO", font_size=14, color=WHITE, weight=BOLD).move_to(go)
    label = Text("MONOPOLY", font_size=22, color=DARK, weight=BOLD).move_to(
        [0, 0, 0])
    deck = RoundedRectangle(corner_radius=0.05, width=0.55, height=0.40,
                            fill_color=WHITE, fill_opacity=1,
                            stroke_color=DARK, stroke_width=1.5).move_to(
        [-1.4, 0.0, 0])
    deck_txt = Text("?", font_size=18, color=DARK, weight=BOLD).move_to(deck)
    board = VGroup(wood_edge, outer, inner, lines, ct, go, go_txt, label, deck, deck_txt)
    board.scale(scale)
    return board


def make_coin(r=0.35, face="heads"):
    c = Circle(radius=r, fill_color=GOLD, fill_opacity=1,
               stroke_color=DARK, stroke_width=2.5)
    rim = Circle(radius=r * 0.76, fill_color=GOLD_DARK, fill_opacity=1,
                 stroke_color=DARK, stroke_width=1.5)
    star = Star(n=5, outer_radius=r * 0.28, inner_radius=r * 0.12,
                fill_color="#FFF6E8", fill_opacity=1, stroke_width=0).move_to(c)
    letter = Text("H" if face == "heads" else "T", font_size=int(30 * r * 2.4),
                  color=DARK, weight=BOLD).move_to(c)
    ticks = VGroup()
    for k in range(12):
        a = k * 30 * DEGREES
        ticks.add(Line([r*0.88*math.cos(a), r*0.88*math.sin(a), 0],[r*0.97*math.cos(a), r*0.97*math.sin(a), 0], color=DARK, stroke_width=max(1,int(r*6))))
    shine = Arc(radius=r*0.55, start_angle=40*DEGREES, angle=80*DEGREES, color=WHITE, stroke_width=max(2,int(r*10)), stroke_opacity=0.8).move_to(c.get_center()+UP*r*0.1)
    return VGroup(c, rim, ticks, star, letter, shine)


def make_die(value=5, s=0.55):
    face = RoundedRectangle(corner_radius=0.06, width=s, height=s,
                            fill_color=WHITE, fill_opacity=1,
                            stroke_color=DARK, stroke_width=2.5)
    pos = {
        1: [(0, 0)],
        2: [(-0.22, 0.22), (0.22, -0.22)],
        3: [(-0.22, 0.22), (0, 0), (0.22, -0.22)],
        4: [(-0.22, 0.22), (-0.22, -0.22), (0.22, 0.22), (0.22, -0.22)],
        5: [(-0.22, 0.22), (-0.22, -0.22), (0, 0), (0.22, 0.22), (0.22, -0.22)],
        6: [(-0.22, 0.22), (-0.22, 0), (-0.22, -0.22),
            (0.22, 0.22), (0.22, 0), (0.22, -0.22)],
    }
    dots = VGroup(*[Dot(point=[dx * s, dy * s, 0], radius=s * 0.085,
                        color=DARK) for dx, dy in pos[value]])
    side = Polygon([s/2,-s/2,0],[s/2+0.18*s,-s/2+0.14*s,0],[s/2+0.18*s,s/2+0.14*s,0],[s/2,s/2,0], fill_color="#E8E0D0", fill_opacity=1, stroke_color=DARK, stroke_width=1.5)
    top = Polygon([-s/2,s/2,0],[-s/2+0.18*s,s/2+0.14*s,0],[s/2+0.18*s,s/2+0.14*s,0],[s/2,s/2,0], fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK, stroke_width=1.5)
    return VGroup(side, top, face, dots)


def make_money(count=4, s=1.0):
    bills = VGroup()
    for i in range(max(1, int(count))):
        b = RoundedRectangle(corner_radius=0.04, width=0.72 * s, height=0.17 * s,
                             fill_color=GREEN, fill_opacity=1,
                             stroke_color=DARK, stroke_width=1.5)
        b.move_to([0.012 * i * s, i * 0.115 * s, 0])
        bills.add(b)
        lbl = Text("$", font_size=int(16 * s), color="#FFF6E8",
                   weight=BOLD).move_to(b)
        seal = Circle(radius=0.055*s, fill_color=GOLD, fill_opacity=1, stroke_color=DARK, stroke_width=1).move_to(b.get_center()+RIGHT*0.22*s)
        inner_border = RoundedRectangle(corner_radius=0.03, width=0.64*s, height=0.11*s, fill_opacity=0, stroke_color="#FFF6E8", stroke_width=1, stroke_opacity=0.6).move_to(b)
        bills.add(lbl, seal, inner_border)
    return bills


def make_scale(tilt=0):
    stand = Polygon([0, -0.55, 0], [-0.14, -1.0, 0], [0.14, -1.0, 0],
                    fill_color=DARK, fill_opacity=1, stroke_width=0)
    pole = Line([0, 0, 0], [0, -0.55, 0], color=DARK, stroke_width=4)
    beam = Line([-1.0, 0, 0], [1.0, 0, 0], color=DARK, stroke_width=4)
    beam.rotate(tilt * DEGREES)
    pan_l = Arc(radius=0.30, start_angle=PI, angle=-PI, color=DARK,
                stroke_width=3).move_to(beam.get_start() + DOWN * 0.32)
    pan_r = Arc(radius=0.30, start_angle=PI, angle=-PI, color=DARK,
                stroke_width=3).move_to(beam.get_end() + DOWN * 0.32)
    return VGroup(stand, pole, beam, pan_l, pan_r)


def make_trophy(s=1.0):
    cup = Polygon([-0.28 * s, 0.45 * s, 0], [0.28 * s, 0.45 * s, 0],
                  [0.18 * s, 0.05 * s, 0], [-0.18 * s, 0.05 * s, 0],
                  fill_color=GOLD, fill_opacity=1, stroke_color=DARK,
                  stroke_width=2)
    stem = Rectangle(width=0.10 * s, height=0.18 * s, fill_color=GOLD_DARK,
                     fill_opacity=1, stroke_color=DARK, stroke_width=1).move_to(
        [0, -0.06 * s, 0])
    base = Rectangle(width=0.42 * s, height=0.10 * s, fill_color=DARK,
                     fill_opacity=1, stroke_width=0).move_to([0, -0.19 * s, 0])
    h_l = Arc(radius=0.14 * s, start_angle=-90 * DEGREES, angle=180 * DEGREES,
              color=GOLD_DARK, stroke_width=3).move_to([-0.30 * s, 0.30 * s, 0])
    h_r = Arc(radius=0.14 * s, start_angle=90 * DEGREES, angle=180 * DEGREES,
              color=GOLD_DARK, stroke_width=3).move_to([0.30 * s, 0.30 * s, 0])
    star = Star(n=5, outer_radius=0.10 * s, inner_radius=0.04 * s,
                fill_color="#FFF6E8", fill_opacity=1, stroke_width=0).move_to(
        [0, 0.27 * s, 0])
    shine = Line([-0.12*s,0.38*s,0],[-0.05*s,0.15*s,0], color=WHITE, stroke_width=3, stroke_opacity=0.8)
    return VGroup(cup, stem, base, h_l, h_r, star, shine)


def make_crown():
    body = Polygon([-0.30, 0, 0], [0.30, 0, 0], [0.38, 0.32, 0],
                   [0.14, 0.16, 0], [0, 0.40, 0], [-0.14, 0.16, 0],
                   [-0.38, 0.32, 0], fill_color=GOLD, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2)
    return VGroup(body)


def make_token(color=CORAL):
    c = Circle(radius=0.16, fill_color=color, fill_opacity=1,
               stroke_color=DARK, stroke_width=2)
    top = Circle(radius=0.06, fill_color="#FFF6E8", fill_opacity=1,
                 stroke_width=0).move_to(c.get_center() + UP * 0.02)
    return VGroup(c, top)


def make_hand(s=1.0):
    palm = RoundedRectangle(corner_radius=0.10, width=0.55 * s, height=0.42 * s,
                            fill_color=PEACH, fill_opacity=1,
                            stroke_color=DARK, stroke_width=1.5)
    fingers = VGroup()
    for i in range(3):
        f = RoundedRectangle(corner_radius=0.04, width=0.13 * s, height=0.34 * s,
                             fill_color=PEACH, fill_opacity=1,
                             stroke_color=DARK, stroke_width=1.2)
        f.move_to([(-0.16 + i * 0.16) * s, 0.28 * s, 0])
        fingers.add(f)
    return VGroup(palm, fingers)


def make_bars(a, b):
    base_y = -2.55
    bar1 = Rectangle(width=0.8, height=max(0.05, a), fill_color=CORAL,
                     fill_opacity=1, stroke_color=DARK, stroke_width=1.5)
    bar1.move_to([-0.7, base_y + bar1.height / 2, 0])
    bar2 = Rectangle(width=0.8, height=max(0.05, b), fill_color=BLUE,
                     fill_opacity=1, stroke_color=DARK, stroke_width=1.5)
    bar2.move_to([0.7, base_y + bar2.height / 2, 0])
    axis = Line([-1.6, base_y, 0], [1.6, base_y, 0], color=DARK, stroke_width=2)
    l1 = Text("YOU", font_size=16, color=DARK).next_to(bar1, DOWN, buff=0.07)
    l2 = Text("RIVAL", font_size=16, color=DARK).next_to(bar2, DOWN, buff=0.07)
    v1 = Text(f"{a:.1f}", font_size=18, color=DARK).next_to(bar1, UP, buff=0.07)
    v2 = Text(f"{b:.1f}", font_size=18, color=DARK).next_to(bar2, UP, buff=0.07)
    return VGroup(bar1, bar2, axis, l1, l2, v1, v2)


def make_2x():
    badge = RoundedRectangle(corner_radius=0.12, width=1.0, height=0.55,
                             fill_color=MUSTARD, fill_opacity=1,
                             stroke_color=DARK, stroke_width=2)
    txt = Text("2X", font_size=30, color=DARK, weight=BOLD).move_to(badge)
    return VGroup(badge, txt)


def make_go_arrow():
    return Arrow([-1.2, -2.4, 0], [1.3, -1.55, 0], buff=0, color=TEAL,
                stroke_width=4, max_tip_length_to_length_ratio=0.15)


def make_caption(text, size=26):
    if len(text) > 90:
        cut = text.rfind(" ", 0, 90)
        if cut == -1:
            cut = 90
        text = text[:cut] + "\n" + text[cut + 1:]
    c = Text(text, font_size=size, color=DARK)
    c.move_to([0, -3.52, 0])
    plate = RoundedRectangle(corner_radius=0.10, width=max+c.width+0.55 if False else c.width+0.55, height=c.height+0.28, fill_color="#F7EEDD", fill_opacity=0.92, stroke_color=DARK, stroke_width=1.5, stroke_opacity=0.6).move_to(c.get_center())
    return VGroup(plate, c)


def _paper_sheet(w, h, angle=0, color="#FBF7EF"):
    sheet = Rectangle(width=w, height=h, fill_color=color, fill_opacity=0.92,
                      stroke_color=DARK, stroke_width=1, stroke_opacity=0.25)
    sheet.rotate(angle * DEGREES)
    fold = Line(sheet.get_corner(UR) + LEFT * (w * 0.18),
                sheet.get_corner(UR) + DOWN * (h * 0.22),
                stroke_color=DARK, stroke_width=1, stroke_opacity=0.2)
    return VGroup(sheet, fold)


def build_background(cfg):
    """Paper-collage room.

    The painted sky-blue wooden board is added in the compositing step, so
    no full-frame wall rectangle is drawn here. The same room elements as the
    main video (floor strip, corner/baseboard lines, lamp, scattered papers)
    stay, cut from cardstock / kraft paper.
    """
    style = cfg["style"]
    floor = style.get("floor", FLOOR_TEAL)
    floor_plane = Polygon(
        [-40, -2.95, 0], [40, -2.95, 0], [40, -23, 0], [-40, -23, 0],
        fill_color=floor, fill_opacity=1, stroke_width=0,
    )
    corner = Line([4.2, 4.5, 0], [5.6, -2.95, 0], color=DARK, stroke_width=4, stroke_opacity=0.55)
    baseboard = Line([-40, -2.95, 0], [40, -2.95, 0], color=DARK, stroke_width=4, stroke_opacity=0.6)
    lamp_arm = VGroup(
        Line([-6.8, 4.2, 0], [-5.8, 3.3, 0], color=DARK, stroke_width=4),
        Line([-5.8, 3.3, 0], [-4.9, 3.8, 0], color=DARK, stroke_width=4),
        Line([-4.9, 3.8, 0], [-4.2, 3.1, 0], color=DARK, stroke_width=4),
    )
    lamp_shade = Polygon([-4.7, 3.2, 0], [-3.7, 3.2, 0], [-3.4, 2.5, 0], [-5.0, 2.5, 0],
                         fill_color="#D9C7A7", fill_opacity=1, stroke_color=DARK, stroke_width=2.2)
    lamp_bulb = Circle(radius=0.12, fill_color="#F2D98A", fill_opacity=1,
                       stroke_color=DARK, stroke_width=1).move_to([-4.2, 2.45, 0])
    lamp = VGroup(lamp_arm, lamp_shade, lamp_bulb)
    lamp.set_opacity(0.8)
    papers = VGroup(
        _paper_sheet(1.2, 0.85, angle=8, color="#E9DFC9").move_to([-2.4, -3.30, 0]),
        _paper_sheet(0.9, 0.65, angle=-14, color="#DCCFB4").move_to([2.7, -3.45, 0]),
        _paper_sheet(0.7, 0.5, angle=22, color="#D2C4A6").move_to([1.6, -2.95, 0]),
        _paper_sheet(1.0, 0.7, angle=-5, color="#E4D8BF").move_to([5.8, -3.45, 0]),
    )
    papers.set_opacity(0.85)
    return VGroup(floor_plane, corner, baseboard, lamp, papers)


# ---- beat extras: new moving elements per scene ----
def _star4(r=0.12, color="#FFF2B0"):
    pts = []
    for i in range(8):
        a = i * PI / 4
        rr = r if i % 2 == 0 else r * 0.38
        pts.append([rr * math.cos(a), rr * math.sin(a), 0])
    m = Polygon(*pts, fill_color=color, fill_opacity=1, stroke_width=0)
    return m


def make_extras(beat_id):
    e = VGroup()
    e._kind = beat_id
    if beat_id in ("F001", "F002", "F004", "F013", "F017", "F018", "F020", "F021", "F025", "F027"):
        for (x, y, s) in [(-2.8, 1.9, 0.16), (2.6, 2.1, 0.13), (0.8, 2.6, 0.10), (-0.9, 2.3, 0.12), (3.4, 1.2, 0.09)]:
            e.add(_star4(s).move_to([x, y, 0]))
    if beat_id in ("F004", "F018", "F025"):
        cols = [CORAL, MUSTARD, TEAL, BLUE, "#E8907A"]
        for i in range(16):
            x = -3.4 + (i % 8) * 0.95; y = 2.45 - (i // 8) * 0.55
            r = Rectangle(width=0.20, height=0.10, fill_color=cols[i % 5], fill_opacity=1,
                          stroke_color=DARK, stroke_width=1).move_to([x, y, 0]).rotate((i * 37) % 70 - 35, about_point=[x, y, 0])
            e.add(r)
    if beat_id in ("F005", "F023"):
        for y in (0.4, 0.0, -0.4, -0.8):
            e.add(Line([-3.4, y, 0], [-1.2, y, 0], color=WHITE, stroke_width=2, stroke_opacity=0.6))
            e.add(Line([1.2, y, 0], [3.4, y, 0], color=WHITE, stroke_width=2, stroke_opacity=0.6))
    if beat_id == "F006":
        for (x, y) in [(-1.2, 1.8), (0.0, 2.1), (1.2, 1.8), (0.0, 1.3)]:
            e.add(Circle(radius=0.05, fill_color=DARK, fill_opacity=0.7, stroke_width=0).move_to([x, y, 0]))
    if beat_id == "F019":
        e.add(Line([-2.2, 2.0, 0], [-1.4, 1.2, 0], color=DARK, stroke_width=2, stroke_opacity=0.7))
        e.add(Line([-1.4, 1.2, 0], [-1.9, 0.5, 0], color=DARK, stroke_width=2, stroke_opacity=0.7))
        e.add(Line([2.0, 2.1, 0], [1.3, 1.3, 0], color=DARK, stroke_width=2, stroke_opacity=0.7))
        shade = Ellipse(width=5.5, height=1.4, fill_color="#1F4A50", fill_opacity=0.18, stroke_width=0).move_to([0, 2.4, 0])
        e.add(shade)
    if beat_id in ("F020", "F025"):
        for i in range(6):
            x = -3.6 + i * 0.28
            e.add(Text("$", font_size=22, color=GREEN, weight=BOLD).move_to([x, 1.9 - (i % 3) * 0.35, 0]))
        for i in range(3):
            e.add(Text("$", font_size=18, color=BLUE, weight=BOLD).move_to([3.0 + i * 0.3, 1.7 - (i % 2) * 0.3, 0]))
    if beat_id == "F014":
        for r in (0.7, 0.95, 1.2):
            e.add(Arc(radius=r, start_angle=-70 * DEGREES, angle=120 * DEGREES, color=TEAL, stroke_width=2, stroke_opacity=0.55).move_to([0, 0.8, 0]))
    if beat_id == "F017":
        for r in (0.85, 1.15):
            e.add(Circle(radius=r, fill_opacity=0, stroke_color=MUSTARD, stroke_width=2, stroke_opacity=0.6).move_to([0, 1.0, 0]))
    if beat_id == "F026":
        e.add(Arrow([-1.6, -0.6, 0], [-0.7, 0.7, 0], buff=0, color=GREEN, stroke_width=4))
        e.add(Arrow([0.7, 0.5, 0], [1.5, -0.5, 0], buff=0, color=CORAL, stroke_width=4))
    if beat_id == "F027":
        e.add(Circle(radius=0.55, fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK, stroke_width=2).move_to([2.6, 1.9, 0]))
        e.add(Line([2.6, 1.9, 0], [2.6, 2.3, 0], color=DARK, stroke_width=3))
        e.add(Line([2.6, 1.9, 0], [2.95, 1.75, 0], color=CORAL, stroke_width=3))
    if beat_id == "F029":
        for i, x in enumerate((2.4, 3.1, 3.8)):
            e.add(Text("?", font_size=44, color=CORAL if i == 1 else DARK, weight=BOLD).move_to([x, 2.0 + (i % 2) * 0.3, 0]))
    if beat_id == "F021":
        e.add(Arrow([-1.4, 0.1, 0], [-0.3, 0.1, 0], buff=0, color=GREEN, stroke_width=4))
        e.add(Arrow([1.4, 0.1, 0], [0.3, 0.1, 0], buff=0, color=BLUE, stroke_width=4))
    if beat_id == "F011":
        e.add(Ellipse(width=0.4, height=0.12, fill_color=WHITE, fill_opacity=0.8, stroke_width=0).move_to([0, 1.95, 0]))
    if beat_id == "F015":
        for (x, y) in [(-1.8, 2.6), (1.7, 2.8), (0.2, 3.0)]:
            e.add(_star4(0.14).move_to([x, y, 0]))
    if beat_id == "F012":
        spot = Polygon([-0.8, 3.2, 0], [0.8, 3.2, 0], [2.2, -1.0, 0], [-2.2, -1.0, 0],
                       fill_color="#FFF2B0", fill_opacity=0.12, stroke_width=0).move_to([0, 1.1, 0])
        e.add(spot)
    return e


# ---- beat construction with state-driven updaters ----
def _chars_from(seconds):
    return seconds[0].get("characters", [])


def _get_char(chars, cid):
    for c in chars:
        if c.get("id") == cid:
            return c
    return None


# ---- FACEOFF scene: seconds 3-7, heads only, red fire background ----
def _flame(cx, base_y, w, h, color, opacity=1.0, lean=0.0):
    # teardrop flame: wide base, two shoulders, one tip
    pts = [[cx-w, base_y, 0], [cx+w, base_y, 0],
           [cx+w*0.7, base_y+h*0.45, 0], [cx+lean, base_y+h, 0],
           [cx-w*0.7, base_y+h*0.45, 0]]
    return Polygon(*pts, fill_color=color, fill_opacity=opacity, stroke_width=0)


def make_faceoff_scene(seconds, tracker, cfg):
    """Seconds 3-7: only the two heads, facing each other, competing for
    the crown. Red background with animated fire at the bottom."""
    g = VGroup()
    # expressions from the JSON of this segment (usually neutral);
    # use "angry" energy via brows drawn below, keep identity faces.
    chars = _chars_from(seconds)

    # --- red fire background (covers the teal room) ---
    bg = Rectangle(width=16.22, height=9.5,
                   fill_color="#8E1F14", fill_opacity=1, stroke_width=0)
    bg.move_to([0, 0, 0])
    glow = Rectangle(width=16.22, height=3.4,
                     fill_color="#C73E1D", fill_opacity=0.55, stroke_width=0)
    glow.move_to([0, -2.6, 0])
    g.add(bg, glow)

    # --- flames along the bottom ---
    flames = VGroup()
    flame_specs = [(-6.2, 1.5, 1.7), (-4.9, 1.1, 1.3), (-3.6, 1.6, 2.0),
                   (-2.2, 1.0, 1.15), (-0.9, 1.7, 2.2), (0.4, 1.1, 1.4),
                   (1.8, 1.6, 1.9), (3.2, 1.0, 1.25), (4.6, 1.6, 2.1),
                   (6.0, 1.2, 1.5)]
    for i, (cx, w, h) in enumerate(flame_specs):
        flames.add(_flame(cx, -4.2, w, h, "#E4571E", 0.95, lean=0.12 * ((i % 3) - 1)))
        flames.add(_flame(cx, -4.2, w * 0.62, h * 0.66, "#F4922A", 1.0,
                          lean=-0.08 * (i % 2)))
        flames.add(_flame(cx, -4.2, w * 0.34, h * 0.42, "#FFC94D", 1.0,
                          lean=0.06 * ((i % 2) * 2 - 1)))
    flames._base = [ (f.get_center().copy(), f.width, f.height) for f in flames ]
    g.add(flames)

    # --- embers rising ---
    embers = VGroup()
    ember_base = []
    for i in range(22):
        x = -6.6 + i * 0.63 + (0.2 if i % 2 else -0.15)
        r = 0.045 + (i % 3) * 0.02
        col = "#FFC94D" if i % 2 else "#FF8A3C"
        c = Circle(radius=r, fill_color=col, fill_opacity=0.95, stroke_width=0)
        c.move_to([x, -3.9, 0])
        embers.add(c)
        ember_base.append((x, -3.9, i * 0.37))
    embers._base = ember_base
    g.add(embers)

    # --- VS burst in the middle ---
    burst = Star(n=12, outer_radius=0.95, inner_radius=0.55,
                 fill_color="#F05A4A", fill_opacity=1,
                 stroke_color=DARK, stroke_width=2.5).move_to([0, 0.35, 0])
    vs = Text("VS", font_size=54, color="#FFF6E8", weight=BOLD).move_to([0, 0.35, 0])
    burst_g = VGroup(burst, vs)
    burst_g._bw = [burst_g.width]
    g.add(burst_g)

    # --- crown above the burst: the prize they fight for ---
    crown = make_crown()
    crown.scale_to_fit_width(1.5)
    crown.move_to([0, 2.55, 0])
    crown_g = VGroup(crown)
    g.add(crown_g)

    # --- the two heads only (copied head groups, same identity) ---
    obs_full = make_observer("neutral", "stand", scale=1.0)
    rival_full = make_rival("neutral", scale=1.0)
    obs_head = obs_full._head_group.copy()
    rival_head = rival_full._head_group.copy()
    # face detail bits (cheeks/shine) sit in `detail`, not head_group;
    # big heads read fine without them, eyes/glasses/hair are in head_group.

    HO = 2.35  # head scale-up
    obs_head.scale(HO)
    rival_head.scale(HO)
    # tilt toward each other (confrontation lean)
    obs_head.rotate(-9 * DEGREES, about_point=obs_head.get_center())
    rival_head.rotate(9 * DEGREES, about_point=rival_head.get_center())
    # angry brows: short dark slashes above each head, angled inward
    def angry_brow(x, y, flip):
        b = Line([x - 0.55 * flip, y + 0.28, 0], [x + 0.55 * flip, y - 0.10, 0],
                 color=DARK, stroke_width=9)
        return b
    # place heads left/right, big, near the middle height
    obs_head.move_to([-3.55, 0.55, 0])
    rival_head.move_to([3.55, 0.55, 0])
    brows = VGroup(
        angry_brow(-4.05, 2.05, 1), angry_brow(-3.05, 2.05, 1),
        angry_brow(4.05, 2.05, -1), angry_brow(3.05, 2.05, -1),
    )
    g.add(obs_head, rival_head, brows)

    # --- labels (small, above heads) ---
    you_lbl = Text("YOU", font_size=30, color="#FFF6E8", weight=BOLD).move_to([-3.55, 2.85, 0])
    riv_lbl = Text("RIVAL", font_size=30, color="#FFF6E8", weight=BOLD).move_to([3.55, 2.85, 0])
    g.add(you_lbl, riv_lbl)

    # ---- animation: everything flickers/pulses from the tracker ----
    heads = VGroup(obs_head, rival_head)
    heads._orig = [obs_head.get_center().copy(), rival_head.get_center().copy()]

    def faceoff_upd(m):
        t = float(tracker.get_value())
        # flames flicker (gentle vertical pulse, staggered)
        for i, f in enumerate(flames.submobjects):
            cx, cy0, w0, h0 = flames._base[i][0][0], flames._base[i][0][1], flames._base[i][1], flames._base[i][2]
            s = 1.0 + 0.10 * math.sin(t * 7.0 + i * 1.3) + 0.05 * math.sin(t * 13.0 + i)
            target_h = h0 * s
            f.stretch_to_fit_height(max(0.05, target_h))
            f.move_to([cx, -4.2 + target_h / 2.0, 0])
        # embers rise and wrap
        for i, e in enumerate(embers.submobjects):
            x0, y0, ph = embers._base[i]
            yy = y0 + ((t * 0.55 + ph) % 6.4)
            e.move_to([x0 + 0.12 * math.sin(t * 2.0 + ph * 5.0), yy, 0])
            e.set_opacity(max(0.15, 1.0 - (yy - y0) / 6.4))
        # heads bob toward each other (confrontation push)
        push = 0.16 * (0.5 + 0.5 * math.sin(t * 2.2))
        oc, rc = heads._orig
        obs_head.move_to([oc[0] + push, oc[1] + 0.05 * math.sin(t * 3.1), 0])
        rival_head.move_to([rc[0] - push, rc[1] + 0.05 * math.sin(t * 3.1 + 1.5), 0])
        # VS burst pulses, crown bobs and glows
        bs = 1.0 + 0.07 * math.sin(t * 4.0)
        burst_g.scale_to_fit_width(max(0.05, burst_g._bw[0] * bs))
        crown_g.move_to([0, 2.55 + 0.09 * math.sin(t * 2.6), 0])
        crown_g.set_opacity(0.85 + 0.15 * (0.5 + 0.5 * math.sin(t * 5.0)))

    g.add_updater(faceoff_upd)
    return g


# ---- RULES scene: seconds 7-15, no characters, three icons on a
# chess-board background. The three ideas of the quoted narration:
#   1. "you don't know each other" -> two separate game tokens
#   2. "the rules are the same for all players" -> a level balance scale
#   3. "everything is determined by the chance and skills" -> a die + bulb
def _make_pawn_token(color):
    head = Circle(radius=0.26, fill_color=color, fill_opacity=1,
                  stroke_color=DARK, stroke_width=3).move_to([0, 0.42, 0])
    body = Polygon([-0.42, -0.62, 0], [0.42, -0.62, 0],
                   [0.26, 0.22, 0], [-0.26, 0.22, 0],
                   fill_color=color, fill_opacity=1,
                   stroke_color=DARK, stroke_width=3)
    base = RoundedRectangle(corner_radius=0.05, width=0.95, height=0.20,
                            fill_color=DARK, fill_opacity=1,
                            stroke_width=0).move_to([0, -0.72, 0])
    return VGroup(body, base, head)


def _make_bulb():
    bulb = Circle(radius=0.42, fill_color="#FFD94D", fill_opacity=1,
                  stroke_color=DARK, stroke_width=3).move_to([0, 0.18, 0])
    shine = Arc(radius=0.22, start_angle=110 * DEGREES, angle=70 * DEGREES,
                color=WHITE, stroke_width=5, stroke_opacity=0.9).move_to([0, 0.18, 0])
    cap = RoundedRectangle(corner_radius=0.04, width=0.36, height=0.30,
                           fill_color=DARK, fill_opacity=1,
                           stroke_width=0).move_to([0, -0.36, 0])
    rays = VGroup()
    for a in (90, 45, 135, 20, 160):
        ar = a * DEGREES
        rays.add(Line([0.58 * math.cos(ar), 0.18 + 0.58 * math.sin(ar), 0],
                      [0.80 * math.cos(ar), 0.18 + 0.80 * math.sin(ar), 0],
                      color="#E8A81C", stroke_width=5))
    return VGroup(bulb, shine, cap), rays


def make_rules_scene(seconds, tracker, cfg):
    g = VGroup()
    # --- chess-board background (alternating light / dark squares) ---
    board_bg = VGroup()
    sq = 1.16
    for r_i in range(8):
        for c_i in range(14):
            col = "#F3E6C8" if (r_i + c_i) % 2 == 0 else "#7A5230"
            tile = Square(side_length=sq, fill_color=col, fill_opacity=1,
                          stroke_width=0)
            tile.move_to([(-6.5 + c_i) * sq, (3.5 - r_i) * sq, 0])
            board_bg.add(tile)
    frame = Rectangle(width=15.6, height=8.8, fill_opacity=0,
                      stroke_color=DARK, stroke_width=6).move_to([0, 0, 0])
    g.add(board_bg, frame)

    # --- title plate ---
    title = Text("ONE GAME, SAME RULES", font_size=36, color=DARK,
                 weight=BOLD).move_to([0, 3.35, 0])
    plate_w = title.width + 0.8
    plate = RoundedRectangle(corner_radius=0.10, width=plate_w,
                             height=title.height + 0.35, fill_color="#FFF6E8",
                             fill_opacity=0.96, stroke_color=DARK,
                             stroke_width=3).move_to(title.get_center())
    g.add(plate, title)

    # --- three icon cards ---
    # card 1: two separate game tokens (strangers)
    pawn_l = _make_pawn_token(CORAL)
    pawn_r = _make_pawn_token(BLUE)
    gap = Line([-0.35, 0, 0], [0.35, 0, 0], color=DARK, stroke_width=3)
    gap.set_stroke(opacity=0.45)
    icon1 = VGroup(pawn_l, pawn_r, gap)
    # card 2: level balance scale (same rules for all)
    scale_obj = make_scale(tilt=0)
    scale_obj.scale(1.35)
    eq = Text("=", font_size=60, color=DARK, weight=BOLD)
    icon2 = VGroup(scale_obj, eq)
    # card 3: die (chance) + bulb (skill)
    die = make_die(value=6, s=1.05)
    bulb, rays = _make_bulb()
    bulb.scale(1.15)
    plus = Text("+", font_size=52, color=DARK, weight=BOLD)
    icon3 = VGroup(die, plus, bulb, rays)

    icons = [icon1, icon2, icon3]
    labels = ["STRANGERS", "SAME RULES FOR ALL", "CHANCE + SKILL"]
    card_xs = [-4.55, 0.0, 4.55]
    card_y = -0.25
    cards = VGroup()
    rings = VGroup()
    icon_centers = []
    for i, x in enumerate(card_xs):
        shadow = RoundedRectangle(corner_radius=0.14, width=3.5, height=4.3,
                                  fill_color=DARK, fill_opacity=0.25,
                                  stroke_width=0).move_to([x + 0.09, card_y - 0.09, 0])
        card = RoundedRectangle(corner_radius=0.14, width=3.5, height=4.3,
                                fill_color="#FFF6E8", fill_opacity=1,
                                stroke_color=DARK, stroke_width=3.5).move_to([x, card_y, 0])
        ring = RoundedRectangle(corner_radius=0.16, width=3.78, height=4.58,
                                fill_opacity=0, stroke_color="#E8A81C",
                                stroke_width=7, stroke_opacity=0).move_to([x, card_y, 0])
        lbl = Text(labels[i], font_size=23, color=DARK, weight=BOLD)
        if lbl.width > 3.1:
            lbl.scale_to_fit_width(3.1)
        lbl.move_to([x, card_y - 1.72, 0])
        cards.add(shadow, card)
        rings.add(ring)
        cards.add(lbl)
        # place icon parts around the card centre
        cy = card_y + 0.35
        if i == 0:
            pawn_l.move_to([x - 0.78, cy, 0])
            pawn_r.move_to([x + 0.78, cy, 0])
            gap.move_to([x, cy - 0.15, 0])
        elif i == 1:
            scale_obj.move_to([x, cy + 0.45, 0])
            eq.move_to([x, cy - 1.05, 0])
        else:
            die.move_to([x - 0.85, cy + 0.1, 0])
            plus.move_to([x, cy + 0.1, 0])
            bulb.move_to([x + 0.85, cy + 0.05, 0])
            rays.move_to(bulb.get_center())
        icon_centers.append([x, cy])
    g.add(cards, rings)
    g.add(icon1, icon2, icon3)

    # ---- animation ----
    # store absolute base positions/sizes so nothing drifts
    card_state = [(c.get_center().copy(), c.width, c.height)
                  for c in cards.submobjects]
    pawn_l0 = pawn_l.get_center().copy()
    pawn_r0 = pawn_r.get_center().copy()
    die0 = die.get_center().copy()
    die_w = die.width
    scale0 = scale_obj.get_center().copy()

    def rules_upd(m):
        t = float(tracker.get_value())  # 0..9 over this segment
        # cards: gentle bob; one card glows in turn (one idea per ~3 s)
        for i in range(3):
            u = (t - i * 3.0) / 3.0
            glow = math.sin(math.pi * u) if 0.0 < u < 1.0 else 0.0
            for j, c in enumerate(cards.submobjects):
                if j // 3 != i:
                    continue
                cx0, w0, h0 = card_state[j]
                bob = 0.05 * math.sin(t * 1.8 + i * 2.1)
                c.scale_to_fit_width(max(0.05, w0 * (1.0 + 0.055 * glow)))
                c.move_to([cx0[0], cx0[1] + bob, 0])
            rings.submobjects[i].set_stroke(opacity=0.15 + 0.85 * glow)
        # tokens drift apart and back together (strangers)
        apart = 0.12 + 0.10 * (0.5 + 0.5 * math.sin(t * 1.6))
        pawn_l.move_to([pawn_l0[0] - apart + 0.12, pawn_l0[1], 0])
        pawn_r.move_to([pawn_r0[0] + apart - 0.12, pawn_r0[1], 0])
        # scale stays level, with a small living bob
        scale_obj.move_to([scale0[0], scale0[1] + 0.05 * math.sin(t * 1.8 + 2.1), 0])
        faces = icons[1].submobjects
        eq.move_to([card_xs[1], icon_centers[1][1] - 1.05 + 0.05 * math.sin(t * 1.8 + 2.1), 0])
        # die hops (chance), bulb rays pulse (skill)
        hop = abs(math.sin(t * 3.4)) * 0.16
        die.scale_to_fit_width(die_w * (1.0 + 0.04 * math.sin(t * 6.8)))
        die.move_to([die0[0], die0[1] + hop, 0])
        rays.set_opacity(0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 4.2)))

    g.add_updater(rules_upd)
    return g


# ---- BLACKBOARD scene: seconds 22-37, no players, no table ----
# A big classroom blackboard. Top centre: a heart-eyes emoji with a crown
# (the winner). Chalk drawings under it: two dice first, then two wads of
# bills to their right, with a small gap. Everything is drawn stroke by
# stroke over the 16-second tracker value t = 0..16.
CHALK = "#F4EFE2"


def _heart_shape(width, color, stroke=DARK):
    pts = []
    n = 64
    for i in range(n):
        th = 2 * math.pi * i / n
        x = 16 * math.sin(th) ** 3
        y = (13 * math.cos(th) - 5 * math.cos(2 * th)
             - 2 * math.cos(3 * th) - math.cos(4 * th))
        k = width / 32.0
        pts.append([x * k, y * k, 0])
    return Polygon(*pts, fill_color=color, fill_opacity=1,
                   stroke_color=stroke, stroke_width=2.2)


def _make_blackboard_emoji():
    face_col = "#FFCE3A"
    face = Circle(radius=0.80, fill_color=face_col, fill_opacity=1,
                  stroke_color=DARK, stroke_width=3)
    shine = Arc(radius=0.58, start_angle=112 * DEGREES, angle=54 * DEGREES,
                color="#FFF3C4", stroke_width=5, stroke_opacity=0.85)
    shine.move_to([-0.04, 0.02, 0])
    mouth = Ellipse(width=0.60, height=0.46, fill_color="#5A1B1B",
                    fill_opacity=1, stroke_width=0).move_to([0, -0.30, 0])
    tongue = Ellipse(width=0.32, height=0.18, fill_color="#FF7F8E",
                     fill_opacity=1, stroke_width=0).move_to([0, -0.44, 0])
    cover = Ellipse(width=0.78, height=0.46, fill_color=face_col,
                    fill_opacity=1, stroke_width=0).move_to([0, -0.18, 0])
    eyes = VGroup()
    for cx in (-0.34, 0.34):
        h = _heart_shape(0.44, "#E8384F").move_to([cx, 0.24, 0])
        gl = Circle(radius=0.045, fill_color="#FFD9DF", fill_opacity=0.95,
                    stroke_width=0).move_to([cx - 0.07, 0.32, 0])
        eyes.add(h, gl)
    emoji = VGroup(face, shine, mouth, tongue, cover, eyes)
    emoji._eyes = eyes
    return emoji


def _make_blackboard_crown():
    body = Polygon([-0.56, 0, 0], [0.56, 0, 0], [0.66, 0.50, 0],
                   [0.30, 0.26, 0], [0, 0.62, 0], [-0.30, 0.26, 0],
                   [-0.66, 0.50, 0], fill_color=GOLD, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.5)
    band = Line([-0.54, 0.10, 0], [0.54, 0.10, 0], color=GOLD_DARK,
                stroke_width=5)
    gems = VGroup()
    for x, c in ((-0.34, CORAL), (0.0, TEAL), (0.34, CORAL)):
        gems.add(Circle(radius=0.055, fill_color=c, fill_opacity=1,
                        stroke_color=DARK, stroke_width=1).move_to([x, 0.05, 0]))
    tips = VGroup()
    for p in ((-0.66, 0.50, 0), (0.0, 0.62, 0), (0.66, 0.50, 0)):
        tips.add(Circle(radius=0.05, fill_color="#FFF6E8", fill_opacity=1,
                        stroke_width=0).move_to(p))
    return VGroup(body, band, gems, tips)


def _make_chalk_die(value, s=1.3):
    outline = RoundedRectangle(corner_radius=0.14 * s, width=s, height=s,
                               fill_opacity=0, stroke_color=CHALK,
                               stroke_width=5)
    pos = {
        1: [(0, 0)],
        2: [(-0.22, 0.22), (0.22, -0.22)],
        3: [(-0.22, 0.22), (0, 0), (0.22, -0.22)],
        4: [(-0.22, 0.22), (-0.22, -0.22), (0.22, 0.22), (0.22, -0.22)],
        5: [(-0.22, 0.22), (-0.22, -0.22), (0, 0), (0.22, 0.22), (0.22, -0.22)],
        6: [(-0.22, 0.22), (-0.22, 0), (-0.22, -0.22),
            (0.22, 0.22), (0.22, 0), (0.22, -0.22)],
    }[value]
    dots = VGroup()
    for dx, dy in pos:
        dots.add(Circle(radius=0.10 * s, fill_color=CHALK, fill_opacity=1,
                        stroke_width=0).move_to([dx * s, dy * s, 0]))
    return VGroup(outline, dots)


def _make_chalk_wad(w=1.45, h=0.86):
    outer = RoundedRectangle(corner_radius=0.10, width=w, height=h,
                             fill_opacity=0, stroke_color=CHALK,
                             stroke_width=5)
    inner = RoundedRectangle(corner_radius=0.07, width=w - 0.20,
                             height=h - 0.20, fill_opacity=0,
                             stroke_color=CHALK, stroke_width=2.5,
                             stroke_opacity=0.85)
    band = Rectangle(width=0.44, height=h - 0.12, fill_opacity=0,
                     stroke_color=CHALK, stroke_width=3)
    dollar = Text("$", font_size=54, color=CHALK, weight=BOLD)
    return VGroup(outer, inner, band, dollar)


def make_blackboard_scene(seconds, tracker, cfg):
    g = VGroup()

    # --- wooden frame + dark green board ---
    frame = RoundedRectangle(corner_radius=0.14, width=12.95, height=7.25,
                             fill_color=WOOD_DARK, fill_opacity=1,
                             stroke_color=DARK, stroke_width=3.5)
    board = RoundedRectangle(corner_radius=0.06, width=12.35, height=6.70,
                             fill_color="#1F4A3C", fill_opacity=1,
                             stroke_color="#122E25", stroke_width=3)
    frame = frame.move_to([0, 0, 0])
    board = board.move_to([0, 0, 0])
    # faint old chalk smudges (texture only)
    smudges = VGroup()
    for (x, y, w, h, op) in ((-3.9, 1.3, 3.4, 1.3, 0.045),
                             (3.2, -1.9, 3.0, 1.1, 0.04),
                             (0.4, 0.4, 2.6, 0.9, 0.03),
                             (-1.8, -2.4, 2.8, 0.8, 0.035)):
        smudges.add(Ellipse(width=w, height=h, fill_color="#DDEFE2",
                            fill_opacity=op, stroke_width=0).move_to([x, y, 0]))
    g.add(frame, board, smudges)

    # --- winner emoji + crown, top centre ---
    emoji = _make_blackboard_emoji()
    face_center = np.array([0.0, 1.92, 0.0])
    emoji.move_to(face_center)
    crown = _make_blackboard_crown()
    crown.scale(1.0)
    crown.move_to([0.0, face_center[1] + 0.78 + 0.26, 0])
    crown.rotate(-7 * DEGREES, about_point=crown.get_center())
    emoji._base_w = emoji.width
    crown._base_w = crown.width
    crown._base_pos = crown.get_center().copy()
    g.add(emoji, crown)

    # small sparkle stars near the crown (beat in after the emoji pops)
    sparks = VGroup()
    for (x, y, r) in ((-1.25, 2.75, 0.15), (1.30, 2.85, 0.13),
                      (1.70, 2.30, 0.10), (-1.70, 2.25, 0.10),
                      (0.0, 3.15, 0.11)):
        sparks.add(_star4(r, color="#FFF2B0").move_to([x, y, 0]))
    g.add(sparks)

    # --- chalk drawings: 2 dice, then 2 wads of bills beside them ---
    die1 = _make_chalk_die(5, 1.30).move_to([-2.35, -0.55, 0])
    die1.rotate(5 * DEGREES, about_point=die1.get_center())
    die2 = _make_chalk_die(3, 1.30).move_to([-0.88, -0.50, 0])
    die2.rotate(-6 * DEGREES, about_point=die2.get_center())
    wad1 = _make_chalk_wad(1.45, 0.86).move_to([1.35, -0.50, 0])
    wad1.rotate(6 * DEGREES, about_point=wad1.get_center())
    wad2 = _make_chalk_wad(1.45, 0.86).move_to([3.05, -0.44, 0])
    wad2.rotate(-5 * DEGREES, about_point=wad2.get_center())
    dice_g = VGroup(die1, die2)
    wads_g = VGroup(wad1, wad2)
    chalks = VGroup(die1, die2, wad1, wad2)
    g.add(chalks)

    # chalk "2X" marks: one above the dice, one above the bills
    two_dice = Text("2X", font_size=58, color=CHALK, weight=BOLD)
    two_dice.move_to([dice_g.get_center()[0], 0.58, 0])
    two_dice.rotate(-5 * DEGREES, about_point=two_dice.get_center())
    two_wads = Text("2X", font_size=58, color=CHALK, weight=BOLD)
    two_wads.move_to([wads_g.get_center()[0], 0.58, 0])
    two_wads.rotate(5 * DEGREES, about_point=two_wads.get_center())
    g.add(two_dice, two_wads)

    # --- draw schedule: descriptors capture final (placed) strokes ---
    draws = []

    def add_partial(mob, t0, t1):
        draws.append({"mob": mob, "base": mob.copy(), "t0": t0, "t1": t1,
                      "mode": "partial", "done": False})

    def add_pop(mob, t0, t1):
        draws.append({"mob": mob, "base": mob.copy(), "t0": t0, "t1": t1,
                      "mode": "pop", "done": False,
                      "center": mob.get_center().copy(),
                      "w": mob.width, "op": mob.get_fill_opacity()})

    # die1
    add_partial(die1[0], 1.15, 2.45)
    for i, dot in enumerate(die1[1]):
        add_pop(dot, 2.50 + i * 0.10, 2.72 + i * 0.10)
    # die2
    add_partial(die2[0], 3.25, 4.55)
    for i, dot in enumerate(die2[1]):
        add_pop(dot, 4.60 + i * 0.12, 4.84 + i * 0.12)
    # wad1
    add_partial(wad1[0], 6.75, 7.65)
    add_partial(wad1[1], 7.45, 8.05)
    add_partial(wad1[2], 7.95, 8.45)
    add_pop(wad1[3], 8.40, 8.85)
    # wad2
    add_partial(wad2[0], 9.35, 10.25)
    add_partial(wad2[1], 10.05, 10.65)
    add_partial(wad2[2], 10.55, 11.05)
    add_pop(wad2[3], 11.00, 11.45)
    # "2X" marks pop in after their drawings finish
    add_pop(two_dice, 11.45, 11.90)
    add_pop(two_wads, 11.90, 12.35)

    for d in draws:
        mob = d["mob"]
        if d["mode"] == "partial":
            mob.set_fill(opacity=0)
            mob.set_stroke(opacity=0)
        else:
            mob.set_fill(opacity=0)
    for d in draws:
        d["base"] = d["mob"].copy()

    stars_base = [(s.get_center().copy(), s.copy()) for s in sparks]
    dice_base_c = dice_g.get_center().copy()
    dice_base_w = dice_g.width
    wads_base_c = wads_g.get_center().copy()
    wads_base_w = wads_g.width
    eyes_base_w = emoji._eyes.width
    eyes_base_c = emoji._eyes.get_center().copy()
    emoji._ang = [0.0]

    def _seg(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _over(t, a, b):
        u = _seg(t, a, b)
        # ease-out with a tiny overshoot
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    def bb_upd(m):
        t = float(tracker.get_value())
        # emoji + crown pop in
        pe = max(0.001, _over(t, 0.15, 0.95))
        emoji.scale_to_fit_width(max(0.05, emoji._base_w * pe))
        bob = 0.045 * math.sin((t - 0.95) * 2.0) if t > 0.95 else 0.0
        emoji.move_to([face_center[0], face_center[1] + bob, 0])
        emoji.set_opacity(min(1.0, _seg(t, 0.15, 0.40)))
        # crown follows the emoji head and pops a bit later
        pc = max(0.001, _over(t, 0.70, 1.35))
        crown.scale_to_fit_width(max(0.05, crown._base_w * pc))
        crown.move_to([crown._base_pos[0], crown._base_pos[1] + bob, 0])
        crown.set_opacity(min(1.0, _seg(t, 0.70, 0.95)))
        # heart eyes pulse (only after the emoji pop is over)
        if t > 1.0:
            ep = 1.0 + 0.07 * math.sin(t * 3.0)
            emoji._eyes.scale_to_fit_width(max(0.05, eyes_base_w * ep))
            emoji._eyes.move_to([eyes_base_c[0], eyes_base_c[1] + bob, 0])
        # sparkles twinkle after the crown lands
        ap = _seg(t, 1.1, 1.7)
        for i, s in enumerate(sparks):
            tw = 0.5 + 0.5 * math.sin(t * 3.2 + i * 1.4)
            s.set_opacity(ap * (0.15 + 0.85 * max(0.0, tw) ** 2))
            c0, base_i = stars_base[i]
            s.scale_to_fit_width(max(0.01, base_i.width * (0.75 + 0.35 * tw)))
            s.move_to(c0)
        # chalk drawings: reveal strokes
        for d in draws:
            if d["done"]:
                continue
            t0, t1 = d["t0"], d["t1"]
            mob = d["mob"]
            if t >= t1:
                mob.become(d["base"].copy())
                if d["mode"] == "partial":
                    mob.set_fill(opacity=0)
                    mob.set_stroke(opacity=1)
                else:
                    mob.set_fill(opacity=1)
                d["done"] = True
            elif t > t0:
                u = ease((t - t0) / (t1 - t0))
                if d["mode"] == "partial":
                    part = d["base"].copy()
                    part.pointwise_become_partial(d["base"], 0, max(0.001, u))
                    mob.become(part)
                    mob.set_fill(opacity=0)
                    mob.set_stroke(opacity=1)
                else:
                    mob.become(d["base"].copy())
                    mob.set_fill(opacity=max(0.001, u))
                    mob.scale_to_fit_width(max(0.01, d["w"] * (0.25 + 0.75 * u)))
                    mob.move_to(d["center"])
        # gentle emphasis pulses after everything is drawn
        for grp, base_c, base_w, a in ((dice_g, dice_base_c, dice_base_w, 12.0),
                                       (wads_g, wads_base_c, wads_base_w, 13.6)):
            u = max(0.0, min(1.0, (t - a) / 1.1))
            pulse = math.sin(math.pi * u) if 0.0 < u < 1.0 else 0.0
            grp.scale_to_fit_width(max(0.05, base_w * (1.0 + 0.045 * pulse)))
            grp.move_to(base_c)

    g.add_updater(bb_upd)
    return g


# ---- GAME BOARD scene: seconds 38-49, no players ----
# A big detailed Monopoly board on the left and a score panel on the right.
# Blue is YOU. You buy many properties (with real street names), collect
# capital and the confidence gauge rises toward the victory trophy.
PLAYER_BLUE = "#1E63D6"
PLAYER_BLUE_DARK = "#12438F"
RIVAL_CORAL = "#E4572E"
GROUP_HEX = {
    "brown": "#8B5A2B", "lblue": "#8ED1E8", "pink": "#D93A8C",
    "orange": "#F08A24", "red": "#E23B2E", "yellow": "#F2D02E",
    "green": "#2FA34A", "dblue": "#1F5FBF", "rail": "#5A5A5A",
    "util": "#7A7A7A",
}
# (kind, short label, color group, price)
BOARD_TILES = [
    ("corner", "GO", None, 0),
    ("prop", "MEDITERRANEAN\nAVE", "brown", 60),
    ("chest", "COMMUNITY\nCHEST", None, 0),
    ("prop", "BALTIC\nAVE", "brown", 60),
    ("tax", "INCOME\nTAX", None, 0),
    ("rail", "READING\nRR", "rail", 200),
    ("prop", "ORIENTAL\nAVE", "lblue", 100),
    ("chance", "CHANCE", None, 0),
    ("prop", "VERMONT\nAVE", "lblue", 100),
    ("prop", "CONNECTICUT\nAVE", "lblue", 120),
    ("corner", "JAIL", None, 0),
    ("prop", "ST. CHARLES\nPLACE", "pink", 140),
    ("util", "ELECTRIC\nCO.", "util", 150),
    ("prop", "STATES\nAVE", "pink", 140),
    ("prop", "VIRGINIA\nAVE", "pink", 160),
    ("rail", "PENNSYLVANIA\nRR", "rail", 200),
    ("prop", "ST. JAMES\nPLACE", "orange", 180),
    ("chest", "COMMUNITY\nCHEST", None, 0),
    ("prop", "TENNESSEE\nAVE", "orange", 180),
    ("prop", "NEW YORK\nAVE", "orange", 200),
    ("corner", "FREE\nPARKING", None, 0),
    ("prop", "KENTUCKY\nAVE", "red", 220),
    ("chance", "CHANCE", None, 0),
    ("prop", "INDIANA\nAVE", "red", 220),
    ("prop", "ILLINOIS\nAVE", "red", 240),
    ("rail", "B&O\nRR", "rail", 200),
    ("prop", "ATLANTIC\nAVE", "yellow", 260),
    ("prop", "VENTNOR\nAVE", "yellow", 260),
    ("util", "WATER\nWORKS", "util", 150),
    ("prop", "MARVIN\nGARDENS", "yellow", 280),
    ("corner", "GO TO\nJAIL", None, 0),
    ("prop", "PACIFIC\nAVE", "green", 300),
    ("prop", "N. CAROLINA\nAVE", "green", 300),
    ("chest", "COMMUNITY\nCHEST", None, 0),
    ("prop", "PENNSYLVANIA\nAVE", "green", 320),
    ("rail", "SHORT\nLINE", "rail", 200),
    ("chance", "CHANCE", None, 0),
    ("prop", "PARK\nPLACE", "dblue", 350),
    ("tax", "LUXURY\nTAX", None, 0),
    ("prop", "BOARDWALK", "dblue", 400),
]
# buy schedule: (tile index, time in the 12-second scene)
BLUE_BUYS = [
    (1, 3.10), (3, 3.42), (8, 3.74), (9, 4.06), (11, 4.38),
    (14, 4.70), (16, 5.02), (18, 5.34), (19, 5.66), (23, 5.98),
    (24, 6.30), (26, 6.62), (29, 6.94), (31, 7.26), (34, 7.58),
    (5, 7.90), (37, 8.22), (39, 8.54), (28, 8.86),
]
RIVAL_BUYS = [(6, 1.30), (13, 1.90), (21, 2.50), (32, 6.10)]


def _make_house_icon(stroke_color):
    body = Rectangle(width=0.14, height=0.10, fill_color=WHITE, fill_opacity=1,
                     stroke_color=stroke_color, stroke_width=1.6).move_to([0, -0.04, 0])
    roof = Polygon([-0.10, 0.015, 0], [0.0, 0.105, 0], [0.10, 0.015, 0],
                   fill_color=WHITE, fill_opacity=1,
                   stroke_color=stroke_color, stroke_width=1.6)
    door = Rectangle(width=0.045, height=0.065, fill_color=stroke_color,
                     fill_opacity=1, stroke_width=0).move_to([0, -0.05, 0])
    return VGroup(body, roof, door)


def make_game_scene(seconds, tracker, cfg):
    g = VGroup()
    # full cream table backdrop (covers the room background for this scene)
    table = Rectangle(width=16.2, height=9.3, fill_color="#F2E7D2",
                      fill_opacity=1, stroke_width=0)
    g.add(table)
    S = 7.15
    c = S / 11.0
    BC = (-3.32, 0.0)
    tile_xy = []
    for idx in range(40):
        if idx <= 10:
            col, row = 10 - idx, 0
        elif idx <= 20:
            col, row = 0, idx - 10
        elif idx <= 30:
            col, row = idx - 20, 10
        else:
            col, row = 10, 10 - (idx - 30)
        tile_xy.append(np.array([BC[0] - S / 2 + (col + 0.5) * c,
                                 BC[1] - S / 2 + (row + 0.5) * c, 0.0]))

    def inward(idx):
        if idx in (0, 10, 20, 30):
            return np.array([0.0, 0.0, 0.0])
        if idx <= 9:
            return np.array([0.0, 1.0, 0.0])
        if idx <= 19:
            return np.array([1.0, 0.0, 0.0])
        if idx <= 29:
            return np.array([0.0, -1.0, 0.0])
        return np.array([-1.0, 0.0, 0.0])

    # --- board ---
    board_center = np.array([BC[0], BC[1], 0.0])
    shadow = RoundedRectangle(corner_radius=0.08, width=S + 0.24, height=S + 0.24,
                              fill_color=DARK, fill_opacity=0.25,
                              stroke_width=0).move_to(board_center + np.array([0.09, -0.11, 0]))
    outer = RoundedRectangle(corner_radius=0.08, width=S + 0.16, height=S + 0.16,
                             fill_color="#D9C7A7", fill_opacity=1,
                             stroke_color=DARK, stroke_width=3).move_to(board_center)
    field = Rectangle(width=9 * c, height=9 * c, fill_color="#F6EFDF",
                      fill_opacity=1, stroke_color=DARK, stroke_width=1.5).move_to(board_center)
    board_g = VGroup(shadow, outer, field)
    g.add(board_g)

    overlays = {}   # idx -> {"you": rect/house, "rival": ...}
    events = []
    tile_centers = tile_xy

    for idx, (kind, label, group, price) in enumerate(BOARD_TILES):
        ctr = tile_xy[idx]
        inw = inward(idx)
        if kind == "corner":
            fill = "#FBF2E4" if idx != 0 else "#FBE3DD"
        elif kind == "chance":
            fill = "#FBE7CB"
        elif kind == "chest":
            fill = "#D9ECF7"
        elif kind == "tax":
            fill = "#F6DAD5"
        else:
            fill = "#FCF8EE"
        tile_g = VGroup()
        base = Rectangle(width=c, height=c, fill_color=fill, fill_opacity=1,
                         stroke_color=DARK, stroke_width=1.2).move_to(ctr)
        tile_g.add(base)
        # colour band on the inner edge (toward board centre)
        if group is not None:
            th = 0.13 if kind == "prop" else 0.10
            if abs(inw[0]) > 0.5:
                band = Rectangle(width=th, height=c - 0.02,
                                 fill_color=GROUP_HEX[group], fill_opacity=1,
                                 stroke_color=DARK, stroke_width=0.8)
            else:
                band = Rectangle(width=c - 0.02, height=th,
                                 fill_color=GROUP_HEX[group], fill_opacity=1,
                                 stroke_color=DARK, stroke_width=0.8)
            band.move_to(ctr + inw * (c / 2 - th / 2 - 0.01))
            tile_g.add(band)
        # ownership tint (hidden until bought)
        ov_rect = Rectangle(width=c - 0.025, height=c - 0.025,
                            fill_color=PLAYER_BLUE, fill_opacity=0,
                            stroke_color=PLAYER_BLUE, stroke_width=2.2,
                            stroke_opacity=0).move_to(ctr)
        tile_g.add(ov_rect)
        overlays[idx] = {"you": ov_rect, "rival": None, "pos": ctr}
        # label
        fs = 21 if kind == "corner" else (14 if label.count("\n") == 0 else 11)
        txt = Text(label, font_size=fs, color=DARK, weight=BOLD, line_spacing=0.82)
        maxw = c - 0.10
        maxh = 0.34 if kind == "corner" else (0.30 if label.count("\n") == 0 else 0.43)
        if txt.width > maxw:
            txt.scale_to_fit_width(maxw)
        if txt.height > maxh:
            txt.scale_to_fit_height(maxh)
        if kind in ("corner", "chance", "chest", "tax"):
            txt.move_to(ctr + inw * (-0.02))
            if kind == "corner":
                txt.set_color(CORAL if idx == 0 else DARK)
        else:
            txt.move_to(ctr + np.array([-inw[0] * 0.05, -inw[1] * 0.05 + 0.065, 0]))
        tile_g.add(txt)
        if price > 0:
            ptxt = Text(f"${price}", font_size=10, color=DARK)
            if ptxt.width > 0.42:
                ptxt.scale_to_fit_width(0.42)
            ptxt.move_to(ctr + np.array([-inw[0] * 0.055, -inw[1] * 0.055 - 0.135, 0]))
            tile_g.add(ptxt)
        g.add(tile_g)
        # ownership marker: house icon on the band
        houses = {}
        for owner, col in (("you", PLAYER_BLUE), ("rival", RIVAL_CORAL)):
            h = _make_house_icon(col)
            h.move_to(ctr + inw * (c / 2 - 0.075))
            h.set_opacity(0)
            houses[owner] = h
        tile_root = VGroup()

    # --- centre artwork ---
    logo = Text("MONOPOLY", font_size=54, color="#C0392B", weight=BOLD).move_to(
        board_center + np.array([0, 0.95, 0]))
    sub = Text("PROPERTY TRADING GAME", font_size=16, color=DARK, weight=BOLD).move_to(
        board_center + np.array([0, 0.42, 0]))
    chance_card = VGroup(
        RoundedRectangle(corner_radius=0.07, width=1.55, height=0.95,
                         fill_color="#F7B267", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2),
        Text("CHANCE", font_size=17, color=DARK, weight=BOLD).move_to([0, 0.27, 0]),
        Text("?", font_size=40, color=DARK, weight=BOLD).move_to([0, -0.12, 0]),
    ).rotate(-6 * DEGREES).move_to(board_center + np.array([-1.15, -0.75, 0]))
    chest_title = Text("COMMUNITY CHEST", font_size=12, color=DARK, weight=BOLD)
    chest_title.scale_to_fit_width(1.42)
    chest_title.move_to([0, 0.27, 0])
    chest_card = VGroup(
        RoundedRectangle(corner_radius=0.07, width=1.65, height=0.95,
                         fill_color="#9FD3E8", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2),
        chest_title,
        Text("$", font_size=38, color=DARK, weight=BOLD).move_to([0, -0.12, 0]),
    ).rotate(5 * DEGREES).move_to(board_center + np.array([1.15, -0.75, 0]))
    deco_die = make_die(5, 0.62).rotate(12 * DEGREES).move_to(
        board_center + np.array([0, -1.75, 0]))
    g.add(logo, sub, chance_card, chest_card, deco_die)

    # --- houses + overlays + floating prices on top of the board ---
    house_mobs = {}
    for idx in range(40):
        ctr = tile_xy[idx]
        inw = inward(idx)
        if inward(idx)[0] == 0 and inward(idx)[1] == 0:
            continue
        for owner, col in (("you", PLAYER_BLUE), ("rival", RIVAL_CORAL)):
            h = _make_house_icon(col)
            h.move_to(ctr + inw * (c / 2 - 0.075))
            h.set_opacity(0)
            house_mobs[(idx, owner)] = h
            g.add(h)
    # rival overlays on top too
    for idx, _t0 in RIVAL_BUYS:
        ctr = tile_xy[idx]
        rv = Rectangle(width=c - 0.025, height=c - 0.025,
                       fill_color=RIVAL_CORAL, fill_opacity=0,
                       stroke_color=RIVAL_CORAL, stroke_width=2.2,
                       stroke_opacity=0).move_to(ctr)
        overlays[idx]["rival"] = rv
        g.add(rv)

    event_list = []
    for idx, t0 in BLUE_BUYS:
        price = BOARD_TILES[idx][3]
        lbl = Text(f"+${price}", font_size=17, color=PLAYER_BLUE_DARK, weight=BOLD)
        base_pos = tile_xy[idx] + np.array([0, 0.20, 0])
        lbl.move_to(base_pos)
        lbl.set_opacity(0)
        g.add(lbl)
        event_list.append({"idx": idx, "owner": "you", "t0": t0, "price": price,
                           "lbl": lbl, "lbl_base": base_pos, "rect": overlays[idx]["you"],
                           "house": house_mobs[(idx, "you")]})
    for idx, t0 in RIVAL_BUYS:
        price = BOARD_TILES[idx][3]
        lbl = Text(f"+${price}", font_size=17, color="#B23A1E", weight=BOLD)
        base_pos = tile_xy[idx] + np.array([0, 0.20, 0])
        lbl.move_to(base_pos)
        lbl.set_opacity(0)
        g.add(lbl)
        event_list.append({"idx": idx, "owner": "rival", "t0": t0, "price": price,
                           "lbl": lbl, "lbl_base": base_pos, "rect": overlays[idx]["rival"],
                           "house": house_mobs[(idx, "rival")]})
    event_list.sort(key=lambda e: e["t0"])

    # --- tokens on the board ---
    def path_pos(f):
        f = max(0.0, f)
        i = int(math.floor(f)) % 40
        fr = f - math.floor(f)
        p0 = tile_xy[i]
        p1 = tile_xy[(i + 1) % 40]
        return p0 + (p1 - p0) * fr

    tok_blue = VGroup(
        Circle(radius=0.16, fill_color=PLAYER_BLUE, fill_opacity=1,
               stroke_color=WHITE, stroke_width=3),
        Circle(radius=0.06, fill_color=WHITE, fill_opacity=0.9, stroke_width=0),
    )
    tok_rival = VGroup(
        Circle(radius=0.13, fill_color=RIVAL_CORAL, fill_opacity=1,
               stroke_color=WHITE, stroke_width=2.5),
        Circle(radius=0.05, fill_color=WHITE, fill_opacity=0.9, stroke_width=0),
    )
    tok_blue.move_to(path_pos(0.0))
    tok_rival.move_to(path_pos(0.0))
    g.add(tok_blue, tok_rival)

    # --- right side panel ---
    px = 3.85
    panel_g = VGroup()
    # phase headers
    PHASES = [
        ("GAME ON!", 0.0, 2.25),
        ("A FEW MINUTES LATER...", 2.25, 4.20),
        ("BUYING PROPERTIES", 4.20, 6.55),
        ("COLLECTING CAPITAL", 6.55, 8.95),
        ("CONFIDENCE TO VICTORY", 8.95, 12.0),
    ]
    phase_texts = []
    for i, (lbl, a, b) in enumerate(PHASES):
        tx = Text(lbl, font_size=27, color=PLAYER_BLUE_DARK if i >= 3 else DARK,
                  weight=BOLD)
        if tx.width > 5.5:
            tx.scale_to_fit_width(5.5)
        tx.move_to([px, 3.50, 0])
        tx.set_opacity(0)
        phase_texts.append(tx)
        panel_g.add(tx)

    # YOU card
    you_card = RoundedRectangle(corner_radius=0.10, width=5.85, height=1.72,
                                fill_color="#FFF9EF", fill_opacity=1,
                                stroke_color=PLAYER_BLUE, stroke_width=3.5).move_to([px, 2.12, 0])
    you_head = RoundedRectangle(corner_radius=0.08, width=5.65, height=0.42,
                                fill_color=PLAYER_BLUE, fill_opacity=1,
                                stroke_color=DARK, stroke_width=1.5).move_to([px, 2.79, 0])
    you_head_txt = Text("YOU  ·  BLUE", font_size=22, color=WHITE, weight=BOLD).move_to([px, 2.79, 0])
    you_cash_lbl = Text("CASH", font_size=14, color=DARK, weight=BOLD).move_to([2.0, 2.37, 0])
    you_cash_pos = np.array([2.0, 1.94, 0])
    you_cash = Text("$1,500", font_size=36, color=PLAYER_BLUE_DARK, weight=BOLD).move_to(you_cash_pos)
    you_cash._s = "$1,500"
    you_prop_lbl = Text("PROPERTIES", font_size=14, color=DARK, weight=BOLD).move_to([4.7, 2.37, 0])
    you_prop_pos = np.array([4.7, 1.94, 0])
    you_prop = Text("0", font_size=36, color=PLAYER_BLUE_DARK, weight=BOLD).move_to(you_prop_pos)
    you_prop._s = "0"
    you_track = RoundedRectangle(corner_radius=0.08, width=5.35, height=0.24,
                                 fill_color="#E8DFD0", fill_opacity=0.9,
                                 stroke_color=DARK, stroke_width=1,
                                 stroke_opacity=0.4).move_to([px, 1.42, 0])
    you_bar = Rectangle(width=0.02, height=0.15, fill_color=PLAYER_BLUE,
                        fill_opacity=1, stroke_width=0).move_to([1.24, 1.42, 0])
    panel_g.add(you_card, you_head, you_head_txt, you_cash_lbl, you_cash,
                you_prop_lbl, you_prop, you_track, you_bar)

    # latest deed strip
    deed_card = RoundedRectangle(corner_radius=0.08, width=5.85, height=0.55,
                                 fill_color="#FFF9EF", fill_opacity=1,
                                 stroke_color=DARK, stroke_width=1.2,
                                 stroke_opacity=0.35).move_to([px, 0.93, 0])
    deed_chip = Square(side_length=0.34, fill_color=CORAL, fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.5).move_to([1.32, 0.93, 0])
    deed_txt_pos = np.array([3.78, 0.93, 0])
    deed_txt = Text("DEALS START SOON", font_size=18, color=DARK,
                    weight=BOLD).move_to(deed_txt_pos)
    deed_txt._s = "DEALS START SOON"
    deed_head = Text("LATEST DEED", font_size=12, color=DARK, weight=BOLD)
    deed_head.move_to([1.32, 0.93, 0])
    panel_g.add(deed_card, deed_chip, deed_txt)

    # RIVAL card
    rival_card = RoundedRectangle(corner_radius=0.10, width=5.85, height=1.45,
                                  fill_color="#FFF9EF", fill_opacity=1,
                                  stroke_color=RIVAL_CORAL, stroke_width=3.0).move_to([px, -0.15, 0])
    rival_head = RoundedRectangle(corner_radius=0.08, width=5.65, height=0.38,
                                  fill_color=RIVAL_CORAL, fill_opacity=1,
                                  stroke_color=DARK, stroke_width=1.5).move_to([px, 0.43, 0])
    rival_head_txt = Text("RIVAL  ·  RED", font_size=20, color=WHITE, weight=BOLD).move_to([px, 0.43, 0])
    rival_cash_lbl = Text("CASH", font_size=13, color=DARK, weight=BOLD).move_to([2.0, 0.13, 0])
    rival_cash_pos = np.array([2.0, -0.19, 0])
    rival_cash = Text("$1,500", font_size=30, color="#B23A1E", weight=BOLD).move_to(rival_cash_pos)
    rival_cash._s = "$1,500"
    rival_prop_lbl = Text("PROPERTIES", font_size=13, color=DARK, weight=BOLD).move_to([4.7, 0.13, 0])
    rival_prop_pos = np.array([4.7, -0.19, 0])
    rival_prop = Text("0", font_size=30, color="#B23A1E", weight=BOLD).move_to(rival_prop_pos)
    rival_prop._s = "0"
    rival_track = RoundedRectangle(corner_radius=0.08, width=5.35, height=0.22,
                                   fill_color="#E8DFD0", fill_opacity=0.9,
                                   stroke_color=DARK, stroke_width=1,
                                   stroke_opacity=0.4).move_to([px, -0.52, 0])
    rival_bar = Rectangle(width=0.02, height=0.14, fill_color=RIVAL_CORAL,
                          fill_opacity=1, stroke_width=0).move_to([1.24, -0.52, 0])
    panel_g.add(rival_card, rival_head, rival_head_txt, rival_cash_lbl, rival_cash,
                rival_prop_lbl, rival_prop, rival_track, rival_bar)

    # confidence gauge
    conf_lbl = Text("CONFIDENCE TO WIN", font_size=21, color=DARK,
                    weight=BOLD).move_to([3.05, -1.42, 0])
    conf_track = RoundedRectangle(corner_radius=0.10, width=4.2, height=0.34,
                                  fill_color="#E8DFD0", fill_opacity=0.9,
                                  stroke_color=DARK, stroke_width=1.6).move_to([3.05, -2.05, 0])
    conf_bar = Rectangle(width=0.02, height=0.22, fill_color=PLAYER_BLUE,
                         fill_opacity=1, stroke_width=0).move_to([1.02, -2.05, 0])
    conf_arrow = Triangle(fill_color=PLAYER_BLUE_DARK, fill_opacity=1,
                          stroke_width=0).rotate(-90 * DEGREES)
    conf_arrow.scale_to_fit_height(0.30)
    conf_arrow.move_to([1.15, -2.05, 0])
    panel_g.add(conf_lbl, conf_track, conf_bar, conf_arrow)

    # victory trophy
    trophy = make_trophy()
    trophy.scale_to_fit_width(0.98)
    trophy.move_to([6.02, -2.00, 0])
    trophy._base_w = trophy.width
    trophy._c = trophy.get_center().copy()
    vic_lbl = Text("VICTORY", font_size=20, color=PLAYER_BLUE_DARK,
                   weight=BOLD).move_to([6.02, -1.30, 0])
    v_sparks = VGroup()
    for (dx, dy, r) in ((-0.62, 0.28, 0.10), (0.62, 0.22, 0.09),
                        (0.42, -0.52, 0.08), (-0.48, -0.48, 0.08),
                        (0.0, 0.50, 0.11)):
        v_sparks.add(_star4(r, color="#FFD94D").move_to([6.02 + dx, -2.00 + dy, 0]))
    panel_g.add(trophy, vic_lbl, v_sparks)
    trophy.set_opacity(0)
    vic_lbl.set_opacity(0)
    v_sparks.set_opacity(0)

    # start banner
    banner_plate = RoundedRectangle(corner_radius=0.16, width=4.6, height=1.35,
                                    fill_color=PLAYER_BLUE, fill_opacity=1,
                                    stroke_color=DARK, stroke_width=4).move_to(
        board_center + np.array([0, 0.15, 0]))
    banner_txt = Text("GAME ON!", font_size=54, color=WHITE,
                      weight=BOLD).move_to(board_center + np.array([0, 0.15, 0]))
    banner = VGroup(banner_plate, banner_txt)
    banner._base_w = banner.width
    banner._c = banner.get_center().copy()
    banner.set_opacity(0)
    panel_g.add(banner)

    g.add(panel_g)

    # precompute prices lookup
    def price_of(idx):
        return BOARD_TILES[idx][3]

    events_ordered = sorted(
        [(t0, idx, "you") for idx, t0 in BLUE_BUYS] +
        [(t0, idx, "rival") for idx, t0 in RIVAL_BUYS])
    final_blue_cash = 1500 + sum(price_of(i) for i, _ in BLUE_BUYS) + 95 * len(BLUE_BUYS)

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _win(t, a, b):
        # 0 -> 1 -> 0 window with smooth edges
        if t <= a or t >= b:
            return 0.0
        half = min(0.28, (b - a) / 2.0)
        if t < a + half:
            return ease((t - a) / half)
        if t > b - half:
            return 1.0 - ease((t - (b - half)) / half)
        return 1.0

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    def _set_text(mob, s, pos, size, color):
        if getattr(mob, "_s", None) != s:
            new = Text(s, font_size=size, color=color, weight=BOLD).move_to(pos)
            mob.become(new)
            mob._s = s

    def _bar(bar, left, y, w, maxw):
        ww = max(0.02, maxw * w)
        bar.stretch_to_fit_width(ww)
        bar.move_to([left + ww / 2.0, y, 0])

    house_w = {k: v.width for k, v in house_mobs.items()}

    def game_upd(m):
        t = float(tracker.get_value())
        # phase headers
        for i, (_, a, b) in enumerate(PHASES):
            vis = _win(t, a, b) if i > 0 else (1.0 - _w(t, b - 0.30, b))
            phase_texts[i].set_opacity(vis)
        # banner pop in/out
        if t < 0.05 or t > 2.0:
            banner.set_opacity(0)
        else:
            pin = _w(t, 0.10, 0.55)
            pout = 1.0 - _w(t, 1.45, 1.95)
            bp = max(0.001, _over(t, 0.10, 0.60) * 1.0)
            banner.scale_to_fit_width(max(0.05, banner._base_w * bp))
            banner.move_to(banner._c)
            banner.set_opacity(pin * pout)
        # tokens move around the board
        fb = max(0.0, t - 0.80) * 1.72
        fr = max(0.0, t - 0.80) * 0.62 + 0.30
        pb = path_pos(fb) + np.array([-0.06, 0.07, 0.0])
        pr = path_pos(fr) + np.array([0.09, -0.04, 0.0])
        hop_b = 0.055 * abs(math.sin(math.pi * (fb - math.floor(fb)))) if t > 0.8 else 0.0
        hop_r = 0.035 * abs(math.sin(math.pi * (fr - math.floor(fr)))) if t > 0.8 else 0.0
        tok_blue.move_to(pb + np.array([0, hop_b, 0]))
        tok_rival.move_to(pr + np.array([0, hop_r, 0]))
        # ownership events + floating prices
        bcount = 0
        rcount = 0
        bcash = 1500
        rcash = 1500
        latest = None
        for ev in event_list:
            idx = ev["idx"]
            t0 = ev["t0"]
            own = ev["owner"]
            rect = ev["rect"]
            house = ev["house"]
            col = PLAYER_BLUE if own == "you" else RIVAL_CORAL
            if t <= t0:
                rect.set_fill(opacity=0)
                rect.set_stroke(opacity=0)
                house.set_opacity(0)
            else:
                u = min(1.0, (t - t0) / 0.35)
                e = ease(u)
                rect.set_fill(opacity=0.40 * e)
                rect.set_stroke(opacity=e)
                house.set_opacity(e)
                # tiny pop on the house
                hw = house_w[(idx, own)]
                hs = 0.65 + 0.35 * min(1.15, _over(t, t0, t0 + 0.35))
                house.scale_to_fit_width(max(0.02, hw * hs))
                house.move_to(tile_xy[idx] + inward(idx) * (c / 2 - 0.075))
            # floating "+$price"
            if t0 <= t < t0 + 1.05:
                ul = (t - t0) / 1.05
                ev["lbl"].set_opacity(min(1.0, ul * 10.0) * (1.0 - ul) ** 1.2)
                ev["lbl"].move_to(ev["lbl_base"] + UP * (0.38 * ul))
            else:
                ev["lbl"].set_opacity(0)
            if t > t0:
                if own == "you":
                    bcount += 1
                    bcash += ev["price"]
                else:
                    rcount += 1
                    rcash += ev["price"]
                latest = ev
        # updates only on buy events
        bcash += 95 * bcount
        rcash = max(380, rcash - 95 * bcount)
        _set_text(you_cash, f"${bcash:,}", you_cash_pos, 36, PLAYER_BLUE_DARK)
        _set_text(you_prop, str(bcount), you_prop_pos, 36, PLAYER_BLUE_DARK)
        _set_text(rival_cash, f"${rcash:,}", rival_cash_pos, 30, "#B23A1E")
        _set_text(rival_prop, str(rcount), rival_prop_pos, 30, "#B23A1E")
        _bar(you_bar, 1.24, 1.42, bcount / len(BLUE_BUYS), 5.25)
        _bar(rival_bar, 1.24, -0.52, rcount / len(BLUE_BUYS), 5.25)
        # deed strip
        if latest is None:
            ds = "DEALS START SOON"
            chip_col = CORAL
        else:
            idx = latest["idx"]
            kind, label, group, price = BOARD_TILES[idx]
            nm = label.replace("\n", " ")
            who = "YOU" if latest["owner"] == "you" else "RIVAL"
            ds = f"{nm}  ·  ${price}  ·  {who}"
            chip_col = GROUP_HEX.get(group) or "#BFB6A6"
        if getattr(deed_txt, "_s", None) != ds:
            new = Text(ds, font_size=18, color=DARK, weight=BOLD)
            if new.width > 4.55:
                new.scale_to_fit_width(4.55)
            new.move_to(deed_txt_pos)
            deed_txt.become(new)
            deed_txt._s = ds
            deed_chip.set_fill(color=chip_col)
        # confidence gauge grows with your capital
        conf = max(0.0, min(1.0, 0.24 + 0.76 * (bcash - 1500) / max(1.0, final_blue_cash - 1500)))
        _bar(conf_bar, 1.02, -2.05, conf, 4.06)
        arrow_x = 1.02 + 4.06 * conf + 0.05
        conf_arrow.move_to([min(5.30, arrow_x), -2.05, 0])
        # trophy pops at the end
        if t < 9.25:
            trophy.set_opacity(0)
            vic_lbl.set_opacity(0)
            v_sparks.set_opacity(0)
        else:
            tp = max(0.001, _over(t, 9.25, 9.85))
            trophy.scale_to_fit_width(max(0.05, trophy._base_w * tp))
            trophy.move_to(trophy._c)
            trophy.set_opacity(min(1.0, _w(t, 9.25, 9.55)))
            vic_lbl.set_opacity(_w(t, 9.45, 9.85))
            for j, s in enumerate(v_sparks):
                tw = 0.5 + 0.5 * math.sin(t * 4.0 + j * 1.7)
                s.set_opacity(_w(t, 9.45, 9.85) * (0.25 + 0.75 * max(0.0, tw) ** 2))

    g.add_updater(game_upd)
    return g


# ---- RIVAL PATH scene: seconds 50-58, "what about your rival?" ----
# Three phases driven by t = tracker value (0..9, one unit per second):
#   0.0-2.4  the rival stands alone in a spotlight, a "?" pops above him
#   2.3-5.4  starting line: YOU near GO with 5 bills, RIVAL far from GO with 1 bill
#   5.3-9.0  two paths to one trophy: YOUR path has 3 steps and is short,
#            RIVAL's path has 10 steps, winds and is much longer

def make_rivalpath_scene(seconds, tracker, cfg):
    g = VGroup()
    you_blue = PLAYER_BLUE
    riv_coral = RIVAL_CORAL

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _win(t, a, b, edge=0.30):
        if t <= a or t >= b:
            return 0.0
        if t < a + edge:
            return ease((t - a) / edge)
        if t > b - edge:
            return 1.0 - ease((t - (b - edge)) / edge)
        return 1.0

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    # ================= phase 1: rival alone in a spotlight =================
    p1 = VGroup()
    dim = Rectangle(width=16.4, height=9.4, fill_color="#164046",
                    fill_opacity=0.62, stroke_width=0)
    cone = Polygon([-0.50, 3.75, 0], [0.50, 3.75, 0],
                   [2.70, -2.80, 0], [-2.70, -2.80, 0],
                   fill_color="#FFF2B0", fill_opacity=0.22, stroke_width=0)
    floor_glow = Ellipse(width=4.8, height=0.55, fill_color="#FFF6DA",
                         fill_opacity=0.5, stroke_width=0).move_to([0, -2.72, 0])
    rival = make_rival("surprised", scale=0.85).move_to([0, -0.72, 0])
    q_base = Circle(radius=0.55, fill_color="#FFF6E8", fill_opacity=1,
                    stroke_color=DARK, stroke_width=3)
    q_mark = Text("?", font_size=62, color=CORAL, weight=BOLD).move_to(q_base)
    qb = VGroup(q_base, q_mark).move_to([1.55, 1.55, 0])
    qb_c = qb.get_center().copy()
    qb_w = qb.width
    head_plate = RoundedRectangle(corner_radius=0.16, width=3.6, height=0.72,
                                  fill_color=CORAL, fill_opacity=1,
                                  stroke_color=DARK, stroke_width=3).move_to([0, 3.05, 0])
    head_lbl = VGroup(head_plate, Text("YOUR RIVAL", font_size=36, color=WHITE,
                                       weight=BOLD).move_to(head_plate))
    p1.add(dim, cone, floor_glow, rival, qb, head_lbl)
    g.add(p1)

    # ================= phase 2: the starting line =================
    p2 = VGroup()
    table2 = Rectangle(width=16.4, height=9.4, fill_color="#F2E7D2",
                       fill_opacity=1, stroke_width=0)
    title2 = Text("THE STARTING LINE", font_size=32, color=DARK,
                  weight=BOLD).move_to([0, 3.15, 0])
    p2.add(table2, title2)
    tok2_parts = []
    bill_groups = []

    def _panel(cx, color, dark_col, head_txt, token_tile, money_n, bills_txt):
        grp = VGroup()
        card = RoundedRectangle(corner_radius=0.14, width=6.0, height=4.4,
                                fill_color="#FFF9EF", fill_opacity=1,
                                stroke_color=color, stroke_width=4).move_to([cx, 0.10, 0])
        head = RoundedRectangle(corner_radius=0.10, width=5.7, height=0.52,
                                fill_color=color, fill_opacity=1,
                                stroke_color=DARK, stroke_width=1.5).move_to([cx, 1.98, 0])
        ht = Text(head_txt, font_size=24, color=WHITE, weight=BOLD).move_to([cx, 1.98, 0])
        grp.add(card, head, ht)
        tile_xs = [cx - 2.16 + i * 1.08 for i in range(5)]
        for i, tx in enumerate(tile_xs):
            last = (i == 4)
            sq = Square(side_length=0.72,
                        fill_color="#FBE3DD" if last else "#FBF5E8",
                        fill_opacity=1, stroke_color=DARK,
                        stroke_width=1.5).move_to([tx, 0.42, 0])
            grp.add(sq)
            if last:
                grp.add(Text("GO", font_size=20, color=CORAL,
                             weight=BOLD).move_to([tx, 0.42, 0]))
            else:
                grp.add(Circle(radius=0.06, fill_color=DARK, fill_opacity=0.22,
                               stroke_width=0).move_to([tx, 0.42, 0]))
        txy = tile_xs[token_tile]
        tok = make_token(color).scale(1.25).move_to([txy, 0.56, 0])
        grp.add(tok)
        tok2_parts.append((tok, np.array([txy, 0.56, 0.0])))
        bills = make_money(money_n, 1.2).move_to([cx - 1.55, -1.55, 0])
        grp.add(bills)
        bill_groups.append(bills)
        grp.add(Text(bills_txt, font_size=24, color=dark_col,
                     weight=BOLD).move_to([cx + 0.75, -1.25, 0]))
        return grp

    panel_you = _panel(-3.55, you_blue, you_blue, "YOU  ·  BLUE", 3, 5, "5 BILLS")
    panel_riv = _panel(3.55, riv_coral, "#B23A1E", "RIVAL  ·  RED", 0, 1, "1 BILL")
    tag_you = Text("NEAR GO", font_size=24, color=you_blue,
                   weight=BOLD).move_to([-3.55, 1.25, 0])
    tag_riv = Text("FAR FROM GO", font_size=24, color="#B23A1E",
                   weight=BOLD).move_to([3.55, 1.25, 0])
    vs_c = Circle(radius=0.42, fill_color=MUSTARD, fill_opacity=1,
                  stroke_color=DARK, stroke_width=2.5).move_to([0, 0.2, 0])
    vs_t = Text("VS", font_size=24, color=DARK, weight=BOLD).move_to(vs_c)
    p2.add(panel_you, panel_riv, tag_you, tag_riv, vs_c, vs_t)
    g.add(p2)

    # ================= phase 3: two paths, one trophy =================
    p3 = VGroup()
    table3 = Rectangle(width=16.4, height=9.4, fill_color="#F2E7D2",
                       fill_opacity=1, stroke_width=0)
    trophy3 = make_trophy()
    trophy3.scale_to_fit_width(0.95)
    trophy3.move_to([0, 2.72, 0])
    vic_lbl = Text("VICTORY", font_size=22, color=DARK,
                   weight=BOLD).move_to([0, 3.42, 0])
    p3.add(table3, trophy3, vic_lbl)

    you_curve = VMobject().set_points_smoothly([
        [-5.50, -2.35, 0], [-4.15, -1.25, 0],
        [-2.85, -0.10, 0], [-0.85, 1.95, 0]])
    riv_curve = VMobject().set_points_smoothly([
        [5.40, -2.35, 0], [3.10, -2.50, 0], [1.30, -1.70, 0],
        [2.30, -0.70, 0], [4.70, -0.20, 0], [4.10, 0.75, 0],
        [2.00, 1.00, 0], [1.20, 1.70, 0], [0.50, 2.25, 0]])
    you_line = DashedVMobject(you_curve.copy(), num_dashes=16,
                              dashed_ratio=0.55, color=you_blue, stroke_width=5)
    riv_line = DashedVMobject(riv_curve.copy(), num_dashes=52,
                              dashed_ratio=0.55, color=riv_coral, stroke_width=5)
    p3.add(you_line, riv_line)
    # step markers: 4 tiles on your path (3 moves), 11 tiles on rival's (10 moves)
    for pr in (0.02, 0.34, 0.66, 0.97):
        pt = you_curve.point_from_proportion(pr)
        p3.add(Square(side_length=0.26, fill_color="#FFF9EF", fill_opacity=1,
                      stroke_color=you_blue, stroke_width=2.2).move_to(pt))
    for k in range(11):
        pr = 0.02 + 0.95 * k / 10.0
        pt = riv_curve.point_from_proportion(pr)
        p3.add(Square(side_length=0.26, fill_color="#FFF9EF", fill_opacity=1,
                      stroke_color=riv_coral, stroke_width=2.2).move_to(pt))
    you_tok = make_token(you_blue).scale(1.35)
    riv_tok = make_token(riv_coral).scale(1.35)
    p3.add(you_tok, riv_tok)
    lbl_steps_you = Text("3 STEPS", font_size=28, color=you_blue,
                         weight=BOLD).move_to([-5.55, 0.80, 0])
    lbl_steps_riv = Text("10 STEPS", font_size=28, color="#B23A1E",
                         weight=BOLD).move_to([5.45, 1.25, 0])
    p3.add(lbl_steps_you, lbl_steps_riv)
    g.add(p3)

    st = {"q_scale": 1.0}

    def scene_upd(m):
        t = float(tracker.get_value())
        # ---- phase 1 ----
        v1 = _win(t, -0.15, 2.42, 0.30)
        p1.set_opacity(v1)
        if v1 > 0:
            rival.move_to([0, -0.72 + 0.02 * math.sin(t * 2 * math.pi), 0])
            bob = 0.05 * math.sin(t * 2 * math.pi * 1.2)
            pop = _over(t, 0.35, 0.85)
            qb.scale_to_fit_width(max(0.05, qb_w * min(1.12, pop)))
            qb.move_to(qb_c + UP * bob)
        # ---- phase 2 ----
        v2 = _win(t, 2.32, 5.42, 0.30)
        p2.set_opacity(v2)
        if v2 > 0:
            for i, (tok, base) in enumerate(tok2_parts):
                hop = 0.04 * abs(math.sin(math.pi * (t * (1.6 if i == 0 else 0.7) + i * 0.3)))
                tok.move_to(base + UP * hop)
            for bills in bill_groups:
                bills.set_opacity(v2)
        # ---- phase 3 ----
        v3 = _win(t, 5.32, 9.60, 0.30)
        p3.set_opacity(v3)
        if v3 > 0:
            ty = ease(min(1.0, max(0.0, (t - 5.65) / 1.25)))
            py = 0.02 + 0.95 * ty
            you_tok.move_to(you_curve.point_from_proportion(py) + UP * 0.16)
            tr = 0.44 * ease(min(1.0, max(0.0, (t - 5.85) / 3.2)))
            pr = 0.02 + 0.95 * tr
            hop = 0.05 * abs(math.sin(math.pi * (t * 2.2))) if t < 9.2 else 0.0
            riv_tok.move_to(riv_curve.point_from_proportion(pr) + UP * (0.16 + hop))
            tw = 0.5 + 0.5 * math.sin(t * 5.0)
            trophy3.set_opacity(v3 * (0.88 + 0.12 * tw))

    g.add_updater(scene_upd)
    return g


# Seconds 59-66: game over / winner announced, then winner with crown and
# sunglasses at a press table with microphones and journalists (t = 0..8).
def make_winnerpress_scene(seconds, tracker, cfg):
    import random
    g = VGroup()
    you_blue = PLAYER_BLUE

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _win(t, a, b, edge=0.30):
        if t <= a or t >= b:
            return 0.0
        if t < a + edge:
            return ease((t - a) / edge)
        if t > b - edge:
            return 1.0 - ease((t - (b - edge)) / edge)
        return 1.0

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    # ================= room background (both phases) =================
    wall = Rectangle(width=16.4, height=9.4, fill_color=WALL_TEAL,
                     fill_opacity=1, stroke_width=0)
    floor = Rectangle(width=16.4, height=1.8, fill_color=FLOOR_TEAL,
                      fill_opacity=1, stroke_width=0).move_to([0, -3.30, 0])
    baseboard = Line([-8.2, -2.58, 0], [8.2, -2.58, 0],
                     color="#1F5E66", stroke_width=7)
    glow = Ellipse(width=11.0, height=3.4, fill_color="#FFF6DA",
                   fill_opacity=0.10, stroke_width=0).move_to([0, -0.3, 0])
    g.add(wall, floor, baseboard, glow)

    # ================= phase 1: game over, you win =================
    bs = 3.55
    bx, by = 0.0, 0.10
    c = bs / 11.0
    board_parts = VGroup()
    b_shadow = RoundedRectangle(corner_radius=0.08, width=bs + 0.16,
                                height=bs + 0.16, fill_color=DARK,
                                fill_opacity=0.22, stroke_width=0).move_to(
        [bx + 0.08, by - 0.10, 0])
    b_outer = RoundedRectangle(corner_radius=0.07, width=bs, height=bs,
                               fill_color=BOARD_TAN, fill_opacity=1,
                               stroke_color=DARK, stroke_width=3).move_to([bx, by, 0])
    b_field = Rectangle(width=9 * c, height=9 * c, fill_color="#E9F1E3",
                        fill_opacity=1, stroke_color=DARK,
                        stroke_width=1.5).move_to([bx, by, 0])
    board_parts.add(b_shadow, b_outer, b_field)
    band_cols = [MUSTARD, CORAL, TEAL, you_blue, GREEN, MUSTARD, CORAL, TEAL, you_blue]
    for idx in range(40):
        if idx <= 10:
            col, row = 10 - idx, 0
        elif idx <= 20:
            col, row = 0, idx - 10
        elif idx <= 30:
            col, row = idx - 20, 10
        else:
            col, row = 10, 10 - (idx - 30)
        cx = bx - bs / 2 + (col + 0.5) * c
        cy = by - bs / 2 + (row + 0.5) * c
        corner = idx in (0, 10, 20, 30)
        tile = Rectangle(width=c, height=c,
                         fill_color="#FBE3DD" if idx == 0 else ("#F7EEDD" if corner else "#FCF8EE"),
                         fill_opacity=1, stroke_color=DARK,
                         stroke_width=0.9).move_to([cx, cy, 0])
        board_parts.add(tile)
        if not corner:
            if idx <= 9 or 21 <= idx <= 29:
                bw, bh = c - 0.03, 0.085
            else:
                bw, bh = 0.085, c - 0.03
            # band on the inner edge
            if idx <= 9:
                off = np.array([0.0, c / 2 - 0.05, 0.0])
            elif idx <= 19:
                off = np.array([c / 2 - 0.05, 0.0, 0.0])
            elif idx <= 29:
                off = np.array([0.0, -c / 2 + 0.05, 0.0])
            else:
                off = np.array([-c / 2 + 0.05, 0.0, 0.0])
            band = Rectangle(width=bw, height=bh,
                             fill_color=band_cols[idx % len(band_cols)],
                             fill_opacity=1, stroke_width=0).move_to(
                np.array([cx, cy, 0.0]) + off)
            board_parts.add(band)
        if idx == 0:
            board_parts.add(Text("GO", font_size=12, color=CORAL,
                                 weight=BOLD).move_to([cx, cy, 0]))
    # centre ribbon (sits behind the stamp)
    ribbon = RoundedRectangle(corner_radius=0.05, width=1.25, height=0.30,
                              fill_color=CORAL, fill_opacity=1,
                              stroke_color=DARK, stroke_width=1.5).move_to([bx, by, 0])
    ribbon.rotate(-25 * DEGREES)
    ribbon_txt = Text("MONOPOLY", font_size=12, color="#FFF6E8",
                      weight=BOLD).move_to([bx, by, 0]).rotate(-25 * DEGREES)
    board_parts.add(ribbon, ribbon_txt)
    board1 = board_parts

    tok_you1 = make_token(you_blue).scale(1.6).move_to(
        [bx + 5 * c, by - 4.5 * c, 0])
    tok_riv1 = make_token(RIVAL_CORAL).scale(1.35).move_to(
        [bx + 2.5 * c, by - 4.5 * c, 0])
    tok_you1_c = tok_you1.get_center().copy()
    tok_riv1_c = tok_riv1.get_center().copy()

    # GAME OVER stamp
    st_rect = RoundedRectangle(corner_radius=0.12, width=3.15, height=0.92,
                               fill_color=CREAM, fill_opacity=0.94,
                               stroke_color=CORAL, stroke_width=7)
    st_txt = Text("GAME OVER", font_size=48, color=CORAL, weight=BOLD)
    st_txt.scale_to_fit_width(2.55)
    stamp = VGroup(st_rect, st_txt)
    stamp.move_to([bx, by, 0])
    stamp.rotate(-7 * DEGREES)
    stamp_c = stamp.get_center().copy()
    stamp_w = stamp.width

    # YOU WIN plate
    wp_grp = VGroup()
    wp_rect = RoundedRectangle(corner_radius=0.22, width=6.1, height=1.55,
                               fill_color=you_blue, fill_opacity=1,
                               stroke_color=DARK, stroke_width=4)
    wp_txt = Text("YOU WIN!", font_size=86, color="#FFF6E8", weight=BOLD)
    if wp_txt.width > 5.0:
        wp_txt.scale_to_fit_width(5.0)
    wp_grp.add(wp_rect, wp_txt)
    wp_grp.move_to([0, 0.38, 0])
    wp_c = wp_grp.get_center().copy()
    wp_w = wp_grp.width
    sub_txt = Text("THE GAME IS OVER", font_size=32, color=DARK,
                   weight=BOLD).move_to([0, -0.78, 0])

    # crown above the plate
    win_crown = make_crown()
    win_crown.scale_to_fit_width(1.25)
    # add gold tips and gems
    wc_tips = VGroup()
    f_w = 1.25 / 0.76
    wc_h = 0.40 * f_w
    wc_bottom = -wc_h / 2
    for (px, py) in ((-0.38 * f_w, wc_bottom + 0.32 * f_w),
                     (0.0, wc_bottom + 0.40 * f_w),
                     (0.38 * f_w, wc_bottom + 0.32 * f_w)):
        wc_tips.add(Circle(radius=0.065, fill_color=MUSTARD, fill_opacity=1,
                           stroke_color=DARK, stroke_width=2).move_to([px, py, 0]))
    wc_band = RoundedRectangle(corner_radius=0.03, width=1.25 * 0.97,
                               height=0.13, fill_color=GOLD_DARK,
                               fill_opacity=1, stroke_color=DARK,
                               stroke_width=2).move_to([0, wc_bottom + 0.07, 0])
    wc_gems = VGroup()
    for gx, gcol in ((-0.36, CORAL), (0.0, you_blue), (0.36, CORAL)):
        wc_gems.add(Circle(radius=0.05, fill_color=gcol, fill_opacity=1,
                           stroke_color=DARK, stroke_width=1.5).move_to(
            [gx, wc_bottom + 0.07, 0]))
    win_crown = VGroup(win_crown, wc_tips, wc_band, wc_gems)
    win_crown.move_to([0, 1.55, 0])
    win_crown.rotate(-5 * DEGREES)
    win_crown_c = win_crown.get_center().copy()
    win_crown_orig_w = win_crown.width

    # confetti
    rng = random.Random(11)
    conf_cols = [MUSTARD, CORAL, TEAL, "#FFF3D8", you_blue, CREAM]
    conf = []
    for i in range(64):
        w = rng.uniform(0.10, 0.20)
        h = rng.uniform(0.05, 0.11)
        piece = Rectangle(width=w, height=h, fill_color=conf_cols[i % len(conf_cols)],
                          fill_opacity=1, stroke_width=0)
        conf.append({
            "m": piece,
            "x0": rng.uniform(-7.0, 7.0),
            "y0": rng.uniform(4.2, 6.4),
            "vy": rng.uniform(1.5, 2.5),
            "t0": rng.uniform(1.25, 2.60),
            "amp": rng.uniform(0.2, 0.55),
            "fr": rng.uniform(1.2, 2.6),
            "ph": rng.uniform(0.0, 6.28),
            "rot": rng.uniform(-170.0, 170.0),
            "last": 0.0,
        })

    p1 = VGroup(board1, tok_you1, tok_riv1, stamp, wp_grp, sub_txt, win_crown,
                *[cf["m"] for cf in conf])
    g.add(p1)

    # ================= phase 2: press conference =================
    S = 1.08
    char = make_observer("happy", "stand", scale=S)
    shift = np.array([0.0, -0.50, 0.0]) - char.get_center()
    char.shift(shift)

    def lp(lx, ly):
        return np.array([lx * S, ly * S, 0.0]) + shift

    # desk in front of the character
    desk_front = RoundedRectangle(corner_radius=0.06, width=7.5, height=2.90,
                                  fill_color="#EADFC8", fill_opacity=1,
                                  stroke_color=DARK, stroke_width=3).move_to([0, -2.70, 0])
    desk_trim = Line([-3.6, -1.62, 0], [3.6, -1.62, 0], color=DARK,
                     stroke_width=2, stroke_opacity=0.25)
    desk_top = RoundedRectangle(corner_radius=0.09, width=8.0, height=0.24,
                                fill_color="#FFF6E8", fill_opacity=1,
                                stroke_color=DARK, stroke_width=3).move_to([0, -1.25, 0])
    desk_plate = RoundedRectangle(corner_radius=0.08, width=1.9, height=0.44,
                                  fill_color=you_blue, fill_opacity=1,
                                  stroke_color=DARK, stroke_width=2.5).move_to([0, -2.10, 0])
    desk_lbl = Text("WINNER", font_size=22, color="#FFF6E8",
                    weight=BOLD).move_to([0, -2.10, 0])

    # microphones on the table, pointing at the winner
    def make_mic(head_col, band_col, handle_len):
        root = VGroup()
        handle = RoundedRectangle(corner_radius=0.07, width=0.16,
                                  height=handle_len, fill_color="#2D2A27",
                                  fill_opacity=1, stroke_color=DARK,
                                  stroke_width=2).move_to([0, handle_len / 2, 0])
        band = Rectangle(width=0.20, height=0.17, fill_color=band_col,
                         fill_opacity=1, stroke_color=DARK,
                         stroke_width=1.5).move_to([0, handle_len - 0.15, 0])
        head = Circle(radius=0.215, fill_color=head_col, fill_opacity=1,
                      stroke_color=DARK, stroke_width=2.5).move_to(
            [0, handle_len + 0.15, 0])
        root.add(handle, band, head)
        for dy in (-0.08, 0.0, 0.08):
            half = math.sqrt(max(0.0, 0.215 ** 2 - dy ** 2)) - 0.03
            root.add(Line(head.get_center() + np.array([-half, dy, 0.0]),
                          head.get_center() + np.array([half, dy, 0.0]),
                          color="#6E7A80", stroke_width=2.2,
                          stroke_opacity=0.65))
        return root

    mic_specs = [
        (-3.00, -24, MUSTARD, 1.08, "#B9C2C6"),
        (-2.00, -15, CORAL, 1.26, "#C7CED1"),
        (-1.00, -7, TEAL, 1.00, "#AEB8BD"),
        (0.00, 0, MUSTARD, 1.24, "#C7CED1"),
        (1.00, 7, CORAL, 1.02, "#AEB8BD"),
        (2.00, 15, TEAL, 1.26, "#C7CED1"),
        (3.00, 24, MUSTARD, 1.04, "#B9C2C6"),
    ]
    mics = VGroup()
    for mx, tilt, bcol, hlen, hcol in mic_specs:
        m = make_mic(hcol, bcol, hlen)
        m.rotate(tilt * DEGREES, about_point=[0, 0, 0])
        m.shift([mx, -1.25, 0])
        mics.add(m)

    # journalists: backs of heads in the foreground
    j_cols = ["#1C3F46", "#22343A", "#1B3D3D", "#2A3B42", "#1E3C42", "#24353B"]
    j_specs = [
        (-6.00, -2.96, 0.55, 0.0, None),
        (-3.70, -2.88, 0.58, 0.35, "phone"),
        (-1.35, -3.00, 0.55, 0.9, None),
        (1.05, -2.90, 0.59, 1.5, "pad"),
        (3.45, -3.02, 0.55, 2.1, None),
        (5.85, -2.95, 0.56, 2.7, "phone"),
    ]
    journos = VGroup()
    j_heads = []
    for ji, (jx, jy, jr, ph, acc) in enumerate(j_specs):
        jcol = j_cols[ji % len(j_cols)]
        shoulders = Ellipse(width=1.85, height=1.15, fill_color=jcol,
                            fill_opacity=1, stroke_color="#14343A",
                            stroke_width=2).move_to([jx, -3.62, 0])
        hgrp = VGroup()
        head = Circle(radius=jr, fill_color=jcol, fill_opacity=1,
                      stroke_color="#14343A", stroke_width=2.5).move_to([jx, jy, 0])
        hgrp.add(head)
        for sgn in (-1, 1):
            hgrp.add(Circle(radius=0.10, fill_color=jcol, fill_opacity=1,
                            stroke_color="#14343A", stroke_width=2).move_to(
                [jx + sgn * jr * 0.98, jy - 0.05, 0]))
        # soft rim light on the top-left of each head
        rim = Arc(radius=jr * 0.93, start_angle=105 * DEGREES, angle=80 * DEGREES,
                  color="#4F8C96", stroke_width=4,
                  stroke_opacity=0.55).move_to([jx, jy, 0])
        hgrp.add(rim)
        if ji == 1:  # bun
            hgrp.add(Circle(radius=0.20, fill_color=jcol, fill_opacity=1,
                            stroke_color="#14343A", stroke_width=2).move_to(
                [jx - 0.05, jy + jr + 0.10, 0]))
        if ji == 4:  # short hair tuft
            hgrp.add(Arc(radius=jr * 0.55, start_angle=60 * DEGREES, angle=90 * DEGREES,
                         color="#14343A", stroke_width=3).move_to([jx + 0.05, jy + 0.18, 0]))
        if acc == "phone":
            reach = VGroup()
            reach.add(Line([jx + 0.28, jy - 1.05, 0], [jx + 0.62, jy + 0.58, 0],
                           color=jcol, stroke_width=20, stroke_opacity=1))
            reach.add(Circle(radius=0.17, fill_color=jcol, fill_opacity=1,
                             stroke_color="#14343A", stroke_width=2).move_to(
                [jx + 0.62, jy + 0.62, 0]))
            phone = RoundedRectangle(corner_radius=0.05, width=0.28, height=0.46,
                                     fill_color="#12262B", fill_opacity=1,
                                     stroke_color="#0C1C20", stroke_width=2).move_to(
                [jx + 0.64, jy + 0.98, 0])
            phone.rotate(10 * DEGREES)
            screen = RoundedRectangle(corner_radius=0.03, width=0.20, height=0.34,
                                      fill_color=TEAL, fill_opacity=0.85,
                                      stroke_width=0).move_to([jx + 0.64, jy + 0.98, 0])
            screen.rotate(10 * DEGREES)
            reach.add(phone, screen)
            hgrp.add(reach)
        elif acc == "pad":
            reach = VGroup()
            reach.add(Line([jx + 0.28, jy - 1.05, 0], [jx + 0.60, jy + 0.52, 0],
                           color=jcol, stroke_width=20, stroke_opacity=1))
            reach.add(Circle(radius=0.17, fill_color=jcol, fill_opacity=1,
                             stroke_color="#14343A", stroke_width=2).move_to(
                [jx + 0.60, jy + 0.55, 0]))
            pad = RoundedRectangle(corner_radius=0.04, width=0.46, height=0.58,
                                   fill_color=CREAM, fill_opacity=1,
                                   stroke_color=DARK, stroke_width=2).move_to(
                [jx + 0.66, jy + 0.90, 0])
            pad.rotate(12 * DEGREES)
            reach.add(pad)
            for k in range(3):
                reach.add(Line([jx + 0.50, jy + 0.98 - k * 0.13, 0],
                               [jx + 0.84, jy + 0.90 - k * 0.13, 0],
                               color=DARK, stroke_width=2, stroke_opacity=0.55))
            hgrp.add(reach)
        hgrp_base = hgrp.get_center().copy()
        j_heads.append((hgrp, hgrp_base, ph))
        journos.add(shoulders, hgrp)

    p2_fixed = VGroup(char, desk_front, desk_trim, desk_top, desk_plate, desk_lbl,
                      mics, journos)
    g.add(p2_fixed)

    # sunglasses on the winner
    shades = VGroup()
    for (ex, ey, ew, eh) in ((-0.245, 1.56, 0.50, 0.34),
                             (0.235, 1.54, 0.46, 0.34)):
        lens = RoundedRectangle(corner_radius=0.08, width=ew * S, height=eh * S,
                                fill_color="#1B1411", fill_opacity=1,
                                stroke_color=DARK, stroke_width=3).move_to(lp(ex, ey))
        shades.add(lens)
        shades.add(Line(lp(ex - 0.12, ey + 0.09), lp(ex + 0.02, ey - 0.09),
                        color="#FFF6E8", stroke_width=4, stroke_opacity=0.55))
    shades.add(Line(lp(-0.02, 1.58), lp(0.07, 1.565), color=DARK, stroke_width=6))
    shades.add(Line(lp(-0.49, 1.58), lp(-0.63, 1.56), color=DARK, stroke_width=5))
    shades.add(Line(lp(0.46, 1.56), lp(0.62, 1.54), color=DARK, stroke_width=5))
    shades_base = shades.get_center().copy()

    # crown on the winner
    cw = 1.24 * S
    cr = VGroup()
    body = make_crown()
    body.scale_to_fit_width(cw)
    body.move_to([0, 0, 0])
    b_h = body.height
    b_bot = -b_h / 2
    f_c = cw / 0.76
    cr.add(body)
    for px, py in ((-0.38 * f_c, b_bot + 0.32 * f_c),
                   (0.0, b_bot + 0.40 * f_c),
                   (0.38 * f_c, b_bot + 0.32 * f_c)):
        cr.add(Circle(radius=0.065, fill_color=MUSTARD, fill_opacity=1,
                      stroke_color=DARK, stroke_width=2).move_to([px, py, 0]))
    cr.add(RoundedRectangle(corner_radius=0.03, width=cw * 0.97, height=0.14,
                            fill_color=GOLD_DARK, fill_opacity=1,
                            stroke_color=DARK, stroke_width=2).move_to(
        [0, b_bot + 0.075, 0]))
    for gx, gcol in ((-0.36, CORAL), (0.0, you_blue), (0.36, CORAL)):
        cr.add(Circle(radius=0.055, fill_color=gcol, fill_opacity=1,
                      stroke_color=DARK, stroke_width=1.5).move_to(
            [gx, b_bot + 0.075, 0]))
    head_top_y = lp(0.0, 2.12)[1]
    crown_base = np.array([lp(0.01, 0.0)[0], head_top_y - 0.06 + b_h / 2, 0.0])
    cr.move_to(crown_base)
    cr.rotate(-5 * DEGREES)

    # sparkles around the crown
    sparkles = []
    for sx, sy, sph, sw in ((-1.00, 0.30, 0.0, 0.26), (0.98, 0.18, 1.7, 0.22),
                            (-0.70, 0.92, 3.0, 0.18), (0.62, 0.88, 4.3, 0.20)):
        st = Star(n=4, outer_radius=sw / 2, inner_radius=sw / 7,
                  fill_color="#FFF6E8", fill_opacity=1, stroke_width=0)
        sp = crown_base + np.array([sx, sy, 0.0])
        st.move_to(sp)
        sparkles.append((st, sp, sph, sw))

    g.add(shades, cr)
    for st, sp, sph, sw in sparkles:
        g.add(st)

    # small question bubbles from the journalists
    def make_qb(r, qfs, qc):
        qc = np.array([qc[0], qc[1], 0.0])
        grp = VGroup()
        tail = Polygon([qc[0] - r * 0.22, qc[1] - r * 0.90, 0],
                       [qc[0] + r * 0.30, qc[1] - r * 0.95, 0],
                       [qc[0] - r * 0.05, qc[1] - r * 1.75, 0],
                       fill_color="#FFF6E8", fill_opacity=1,
                       stroke_color=DARK, stroke_width=2.5)
        circ = Circle(radius=r, fill_color="#FFF6E8", fill_opacity=1,
                      stroke_color=DARK, stroke_width=3).move_to(qc)
        mark = Text("?", font_size=qfs, color=CORAL, weight=BOLD).move_to(qc)
        grp.add(tail, circ, mark)
        return grp

    qb_defs = [
        (make_qb(0.50, 56, (-3.70, 1.95)), 4.25, 4.70, 5.42, 5.72),
        (make_qb(0.36, 40, (-4.95, 0.85)), 4.50, 4.90, 5.30, 5.58),
        (make_qb(0.42, 46, (4.85, 0.95)), 4.72, 5.12, 5.46, 5.74),
    ]
    qb_info = []
    for grp, a0, a1, b0, b1 in qb_defs:
        qb_info.append((grp, grp.get_center().copy(), grp.width, a0, a1, b0, b1))
        g.add(grp)

    # big question bubble
    bc = np.array([3.72, 2.44, 0.0])
    q_tail = Polygon([bc[0] - 1.20, bc[1] - 0.70, 0],
                     [bc[0] - 0.62, bc[1] - 0.72, 0],
                     [bc[0] - 1.25, bc[1] - 1.42, 0],
                     fill_color="#FFF9EF", fill_opacity=1,
                     stroke_color=DARK, stroke_width=3)
    q_rect = RoundedRectangle(corner_radius=0.26, width=5.6, height=1.52,
                              fill_color="#FFF9EF", fill_opacity=1,
                              stroke_color=DARK, stroke_width=3).move_to(bc)
    q_txt = Text("WHAT IS THE SECRET\nOF YOUR SUCCESS?", font_size=30,
                 color=DARK, weight=BOLD, line_spacing=1.0).move_to(bc)
    if q_txt.width > 4.95:
        q_txt.scale_to_fit_width(4.95)
    q_bubble = VGroup(q_tail, q_rect, q_txt)
    q_base_w = q_bubble.width
    g.add(q_bubble)

    def scene_upd(m):
        t = float(tracker.get_value())
        # ================= phase 1 =================
        v1_out = 1.0 - _w(t, 3.20, 3.50)
        show1 = _w(t, 0.02, 0.35) * v1_out
        # board dims when the winner plate arrives
        b_dim = 1.0 - 0.80 * _w(t, 1.30, 1.70)
        board1.set_opacity(show1 * b_dim)
        # tokens
        tok_v = _w(t, 0.22, 0.50) * v1_out
        tok_you1.set_opacity(tok_v)
        tok_riv1.set_opacity(tok_v * 0.95)
        hop_y = 0.0
        if 0.45 < t < 2.8:
            hop_y = 0.06 * abs(math.sin(math.pi * t * 1.6))
        tok_you1.move_to(tok_you1_c + UP * hop_y)
        tok_riv1.move_to(tok_riv1_c)
        # stamp
        st_op = _w(t, 0.50, 0.72) * (1.0 - _w(t, 1.30, 1.60)) * v1_out
        stamp.set_opacity(st_op)
        sp = min(1.0, max(0.0, _over(t, 0.50, 0.95)))
        stamp.scale_to_fit_width(max(0.05, stamp_w * (0.15 + 0.85 * sp)))
        stamp.move_to(stamp_c)
        # win plate
        wp_op = _w(t, 1.55, 1.78) * v1_out
        wp_grp.set_opacity(wp_op)
        wpop = max(0.0, _over(t, 1.58, 2.05))
        wp_grp.scale_to_fit_width(max(0.05, wp_w * min(1.10, max(0.02, wpop))))
        wp_grp.move_to(wp_c)
        sub_txt.set_opacity(_w(t, 1.95, 2.25) * v1_out)
        # win crown
        wc_op = _w(t, 1.92, 2.08) * v1_out
        win_crown.set_opacity(wc_op)
        wcp = max(0.0, _over(t, 1.95, 2.42))
        win_crown.scale_to_fit_width(max(0.05, win_crown_orig_w * min(1.12, max(0.02, wcp))))
        wbob = 0.05 * math.sin(t * 3.2)
        win_crown.move_to(win_crown_c + UP * wbob)
        # confetti
        for cf in conf:
            piece = cf["m"]
            dt = t - cf["t0"]
            if dt <= 0 or t >= 3.80:
                piece.set_opacity(0.0)
                continue
            x = cf["x0"] + cf["amp"] * math.sin(cf["fr"] * dt + cf["ph"])
            y = cf["y0"] - cf["vy"] * dt
            if y < -4.15:
                piece.set_opacity(0.0)
                continue
            ang = cf["rot"] * dt
            piece.rotate(ang - cf["last"], about_point=piece.get_center())
            cf["last"] = ang
            piece.move_to([x, y, 0.0])
            piece.set_opacity(_w(dt, 0.0, 0.08) * v1_out)

        # ================= phase 2 =================
        v2 = _win(t, 3.44, 8.60, 0.34)
        p2_fixed.set_opacity(v2)
        if v2 > 0:
            for hg, hbase, ph in j_heads:
                hg.move_to(hbase + UP * 0.045 * math.sin(t * 2.3 + ph))
        # shades slide down onto the eyes
        sh_op = _w(t, 4.02, 4.28) * v2
        shades.set_opacity(sh_op)
        sh_u = ease(min(1.0, max(0.0, (t - 4.02) / 0.34)))
        shades.move_to(shades_base + UP * 0.30 * (1.0 - sh_u))
        # crown drops onto the head
        cr_op = _w(t, 3.98, 4.12) * v2
        cr.set_opacity(cr_op)
        cr_u = ease(min(1.0, max(0.0, (t - 4.02) / 0.42)))
        drop = 1.20 * (1.0 - cr_u)
        if t > 4.44:
            drop += 0.09 * math.exp(-5.0 * (t - 4.44)) * abs(math.sin((t - 4.44) * 11.0))
        cr.move_to(crown_base + UP * drop)
        # sparkles
        for st, sp, sph, sw in sparkles:
            tw = 0.5 + 0.5 * math.sin(t * 6.0 + sph)
            st.set_opacity(_w(t, 4.42, 4.60) * tw * v2)
            st.scale_to_fit_width(max(0.02, sw * (0.45 + 0.55 * tw)))
            st.move_to(sp + UP * 0.05 * math.sin(t * 2.0 + sph))
        # small question bubbles
        for grp, qc, qw, a0, a1, b0, b1 in qb_info:
            qop = _w(t, a0, a0 + 0.10) * (1.0 - _w(t, b0, b1)) * v2
            grp.set_opacity(qop)
            pop = max(0.0, _over(t, a0, a1))
            grp.scale_to_fit_width(max(0.03, qw * min(1.14, max(0.03, pop))))
            grp.move_to(qc + UP * 0.045 * math.sin(t * 2.6 + a0 * 3.0))
        # big question bubble
        qop = _w(t, 5.50, 5.64) * v2
        q_bubble.set_opacity(qop)
        qpop = max(0.0, _over(t, 5.52, 6.02))
        q_bubble.scale_to_fit_width(max(0.05, q_base_w * min(1.12, max(0.02, qpop))))
        q_bubble.move_to(bc + UP * 0.04 * math.sin(t * 4.6))

    g.add_updater(scene_upd)
    return g


# ---- CHANCESKILL scene: seconds 67-77, split screen ----
# Left: a coin flips in the air above a blackboard; chalk writes "CHANCE".
# Right: the main character in a black suit and sunglasses speaks on a
# motivational seminar stage. Three symbol badges appear in narration order:
# smart decisions (bulb + check), right strategies (target + arrow), skills
# (medal + star), then a trophy for victory.

def _make_motivator(expression="happy", scale=1.0):
    g = VGroup()
    s = scale
    skin = PEACH
    suit = "#17171F"
    suit_hi = "#2B2B3C"
    shirt = "#FFF6E8"
    tie_col = "#B23A48"
    sl = 2.5 * s

    shadow = Ellipse(width=2.0 * s, height=0.22 * s, fill_color=DARK,
                     fill_opacity=0.14, stroke_width=0).move_to([0, -2.80 * s, 0])
    leg_l = Polygon([-0.44 * s, -0.50 * s, 0], [-0.03 * s, -0.50 * s, 0],
                    [-0.08 * s, -2.46 * s, 0], [-0.36 * s, -2.46 * s, 0],
                    fill_color=suit, fill_opacity=1, stroke_color=DARK, stroke_width=sl)
    leg_r = Polygon([0.03 * s, -0.50 * s, 0], [0.44 * s, -0.50 * s, 0],
                    [0.36 * s, -2.46 * s, 0], [0.08 * s, -2.46 * s, 0],
                    fill_color=suit, fill_opacity=1, stroke_color=DARK, stroke_width=sl)
    crease_l = Line([-0.24 * s, -0.62 * s, 0], [-0.22 * s, -2.38 * s, 0],
                    color=suit_hi, stroke_width=2 * s)
    crease_r = Line([0.24 * s, -0.62 * s, 0], [0.22 * s, -2.38 * s, 0],
                    color=suit_hi, stroke_width=2 * s)
    shoe_l = RoundedRectangle(corner_radius=0.07 * s, width=0.56 * s, height=0.25 * s,
                              fill_color="#0D0D12", fill_opacity=1, stroke_color=DARK,
                              stroke_width=2 * s).move_to([-0.28 * s, -2.60 * s, 0])
    shoe_r = RoundedRectangle(corner_radius=0.07 * s, width=0.56 * s, height=0.25 * s,
                              fill_color="#0D0D12", fill_opacity=1, stroke_color=DARK,
                              stroke_width=2 * s).move_to([0.29 * s, -2.60 * s, 0])
    shoe_sh = VGroup(
        Arc(radius=0.10 * s, start_angle=30 * DEGREES, angle=90 * DEGREES,
            color=WHITE, stroke_width=2 * s, stroke_opacity=0.65).move_to([-0.36 * s, -2.58 * s, 0]),
        Arc(radius=0.10 * s, start_angle=30 * DEGREES, angle=90 * DEGREES,
            color=WHITE, stroke_width=2 * s, stroke_opacity=0.65).move_to([0.21 * s, -2.58 * s, 0]),
    )

    jacket = RoundedRectangle(corner_radius=0.16 * s, width=1.14 * s, height=1.54 * s,
                              fill_color=suit, fill_opacity=1, stroke_color=DARK,
                              stroke_width=sl).move_to([0, 0.17 * s, 0])
    shirt_v = Polygon([-0.21 * s, 0.93 * s, 0], [0.21 * s, 0.93 * s, 0], [0, 0.10 * s, 0],
                      fill_color=shirt, fill_opacity=1, stroke_color=DARK,
                      stroke_width=1.5 * s)
    lap_l = Polygon([-0.46 * s, 0.90 * s, 0], [-0.13 * s, 0.90 * s, 0],
                    [0, 0.10 * s, 0], [-0.30 * s, 0.26 * s, 0],
                    fill_color=suit_hi, fill_opacity=1, stroke_color=DARK,
                    stroke_width=1.8 * s)
    lap_r = Polygon([0.13 * s, 0.90 * s, 0], [0.46 * s, 0.90 * s, 0],
                    [0.30 * s, 0.26 * s, 0], [0, 0.10 * s, 0],
                    fill_color=suit_hi, fill_opacity=1, stroke_color=DARK,
                    stroke_width=1.8 * s)
    collar_l = Polygon([-0.21 * s, 0.93 * s, 0], [-0.02 * s, 0.93 * s, 0],
                       [-0.09 * s, 0.72 * s, 0],
                       fill_color=shirt, fill_opacity=1, stroke_color=DARK,
                       stroke_width=1.5 * s)
    collar_r = Polygon([0.02 * s, 0.93 * s, 0], [0.21 * s, 0.93 * s, 0],
                       [0.09 * s, 0.72 * s, 0],
                       fill_color=shirt, fill_opacity=1, stroke_color=DARK,
                       stroke_width=1.5 * s)
    tie_knot = Polygon([0, 0.84 * s, 0], [-0.075 * s, 0.76 * s, 0],
                       [0, 0.69 * s, 0], [0.075 * s, 0.76 * s, 0],
                       fill_color=tie_col, fill_opacity=1, stroke_color=DARK,
                       stroke_width=1.5 * s)
    tie = Polygon([-0.06 * s, 0.69 * s, 0], [0.06 * s, 0.69 * s, 0],
                  [0.095 * s, 0.26 * s, 0], [0, 0.12 * s, 0], [-0.095 * s, 0.26 * s, 0],
                  fill_color=tie_col, fill_opacity=1, stroke_color=DARK,
                  stroke_width=1.5 * s)
    tie_stripe = Line([-0.045 * s, 0.56 * s, 0], [0.02 * s, 0.56 * s, 0],
                      color="#FFD9D9", stroke_width=2 * s, stroke_opacity=0.35)
    buttons = VGroup(*[
        Circle(radius=0.04 * s, fill_color="#3A3A4C", fill_opacity=1,
               stroke_color=DARK, stroke_width=1 * s).move_to([0.03 * s, (-0.08 - i * 0.24) * s, 0])
        for i in range(2)])
    pocket = Polygon([0.26 * s, 0.54 * s, 0], [0.50 * s, 0.54 * s, 0],
                     [0.40 * s, 0.68 * s, 0],
                     fill_color=shirt, fill_opacity=1, stroke_color=DARK,
                     stroke_width=1.2 * s)
    neck = Rectangle(width=0.24 * s, height=0.18 * s, fill_color=skin,
                     fill_opacity=1, stroke_color=DARK,
                     stroke_width=2 * s).move_to([0, 0.98 * s, 0])

    head = Circle(radius=0.62 * s, fill_color=skin, fill_opacity=1,
                  stroke_color=DARK, stroke_width=3.2 * s).move_to([0, 1.52 * s, 0])
    ear_l = Circle(radius=0.14 * s, fill_color=skin, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.5 * s).move_to([-0.60 * s, 1.52 * s, 0])
    ear_r = ear_l.copy().move_to([0.60 * s, 1.52 * s, 0])
    ear_in_l = Circle(radius=0.05 * s, fill_color=SKIN_SHADOW, fill_opacity=1,
                      stroke_color=DARK, stroke_width=1 * s).move_to([-0.60 * s, 1.52 * s, 0])
    ear_in_r = ear_in_l.copy().move_to([0.60 * s, 1.52 * s, 0])
    curly = _spiral(0.16 * s, 2.20 * s, turns=2.4, r1=0.17 * s, r0=0.03 * s)
    curly.set_color(DARK).set_stroke(width=6 * s)
    hair_tufts = VGroup(
        Line([-0.30 * s, 2.04 * s, 0], [-0.18 * s, 2.13 * s, 0], color=DARK, stroke_width=2 * s),
        Line([0.30 * s, 2.02 * s, 0], [0.41 * s, 2.08 * s, 0], color=DARK, stroke_width=2 * s),
    )
    eb_l = Arc(radius=0.22 * s, start_angle=40 * DEGREES, angle=95 * DEGREES,
               color=DARK, stroke_width=5 * s).move_to([-0.27 * s, 1.51 * s, 0])
    eb_r = Arc(radius=0.22 * s, start_angle=45 * DEGREES, angle=95 * DEGREES,
               color=DARK, stroke_width=5 * s).move_to([0.27 * s, 1.51 * s, 0])

    # sunglasses
    lens_l = RoundedRectangle(corner_radius=0.10 * s, width=0.52 * s, height=0.36 * s,
                              fill_color="#101014", fill_opacity=1,
                              stroke_color="#050507", stroke_width=4 * s).move_to([-0.26 * s, 1.56 * s, 0])
    lens_r = RoundedRectangle(corner_radius=0.10 * s, width=0.48 * s, height=0.33 * s,
                              fill_color="#101014", fill_opacity=1,
                              stroke_color="#050507", stroke_width=4 * s).move_to([0.24 * s, 1.555 * s, 0])
    gloss = VGroup(
        Line([-0.40 * s, 1.66 * s, 0], [-0.24 * s, 1.46 * s, 0], color=WHITE,
             stroke_width=5 * s, stroke_opacity=0.55),
        Line([-0.29 * s, 1.66 * s, 0], [-0.19 * s, 1.53 * s, 0], color=WHITE,
             stroke_width=3 * s, stroke_opacity=0.4),
        Line([9 * DEGREES * 0 + 0.10 * s, 1.64 * s, 0], [0.23 * s, 1.47 * s, 0], color=WHITE,
             stroke_width=4.5 * s, stroke_opacity=0.5),
        Line([0.35 * s, 1.64 * s, 0], [0.33 * s, 1.57 * s, 0], color=WHITE,
             stroke_width=3 * s, stroke_opacity=0.35),
    )
    bridge = Line([-0.01 * s, 1.57 * s, 0], [0.01 * s, 1.56 * s, 0],
                  color="#050507", stroke_width=5 * s)
    temple_l = Line([-0.51 * s, 1.58 * s, 0], [-0.63 * s, 1.56 * s, 0],
                    color="#050507", stroke_width=5 * s)
    temple_r = Line([0.47 * s, 1.57 * s, 0], [0.63 * s, 1.55 * s, 0],
                    color="#050507", stroke_width=5 * s)

    nose = Polygon([0, 1.42 * s, 0], [-0.06 * s, 1.32 * s, 0], [0.05 * s, 1.32 * s, 0],
                   fill_color=skin, fill_opacity=1, stroke_color=DARK,
                   stroke_width=2 * s)
    mouth = Ellipse(width=0.25 * s, height=0.11 * s, fill_color="#4A2323",
                    fill_opacity=1, stroke_color=DARK, stroke_width=2.5 * s).move_to([0, 1.26 * s, 0])
    teeth = Line([-0.10 * s, 1.29 * s, 0], [0.10 * s, 1.29 * s, 0], color="#FFF6E8",
                 stroke_width=2.5 * s, stroke_opacity=0.85)
    cheek_l = Ellipse(width=0.20 * s, height=0.11 * s, fill_color=CHEEK,
                      fill_opacity=0.40, stroke_width=0).move_to([-0.36 * s, 1.35 * s, 0])
    cheek_r = cheek_l.copy().move_to([0.36 * s, 1.35 * s, 0])

    # arms: suit sleeves, white cuffs, hands
    def sleeve(sh, el, hp):
        grp = VGroup()
        grp.add(Line(sh, el, color=DARK, stroke_width=21 * s),
                Line(el, hp, color=DARK, stroke_width=21 * s))
        grp.add(Line(sh, el, color=suit, stroke_width=15 * s),
                Line(el, hp, color=suit, stroke_width=15 * s))
        d = np.array(hp) - np.array(el)
        dn = d / (np.linalg.norm(d) + 1e-9)
        cuff_c = np.array(hp) - dn * 0.17 * s
        perp = np.array([-dn[1], dn[0], 0.0])
        cuff = Line(cuff_c - perp * 0.10 * s, cuff_c + perp * 0.10 * s,
                    color=shirt, stroke_width=5 * s)
        grp.add(cuff)
        hand_c = np.array(hp) + dn * 0.05 * s
        hand = Circle(radius=0.115 * s, fill_color=skin, fill_opacity=1,
                      stroke_color=DARK, stroke_width=2.2 * s).move_to(hand_c)
        thumb = Circle(radius=0.055 * s, fill_color=skin, fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.8 * s).move_to(
            hand_c + perp * 0.10 * s + dn * 0.02 * s)
        grp.add(hand, thumb)
        grp.add(Circle(radius=0.075 * s, fill_color=suit_hi, fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.8 * s).move_to(el))
        return grp

    piv_r = np.array([0.50 * s, 0.80 * s, 0.0])
    piv_l = np.array([-0.50 * s, 0.80 * s, 0.0])
    arm_r = sleeve((0.50 * s, 0.80 * s, 0), (0.86 * s, 0.28 * s, 0), (1.06 * s, -0.28 * s, 0))
    arm_l = sleeve((-0.50 * s, 0.80 * s, 0), (-0.86 * s, 0.28 * s, 0), (-1.06 * s, -0.28 * s, 0))
    sh_l = Circle(radius=0.09 * s, fill_color=suit_hi, fill_opacity=1,
                  stroke_color=DARK, stroke_width=1.8 * s).move_to(piv_l)
    sh_r = Circle(radius=0.09 * s, fill_color=suit_hi, fill_opacity=1,
                  stroke_color=DARK, stroke_width=1.8 * s).move_to(piv_r)

    head_group = VGroup(head, ear_l, ear_r, ear_in_l, ear_in_r, curly, hair_tufts,
                        eb_l, eb_r, lens_l, lens_r, gloss, bridge, temple_l, temple_r,
                        nose, mouth, teeth, cheek_l, cheek_r)
    g.add(shadow, leg_l, leg_r, crease_l, crease_r, shoe_l, shoe_r, shoe_sh,
          jacket, shirt_v, lap_l, lap_r, collar_l, collar_r, tie_knot, tie, tie_stripe,
          buttons, pocket, neck, head_group,
          arm_l, arm_r, sh_l, sh_r)
    g._head_group = head_group
    g._arm_l_group = arm_l
    g._arm_r_group = arm_r
    g._mouth = mouth
    g._teeth = teeth
    g._piv_l = piv_l
    g._piv_r = piv_r
    return g


def _sym_badge(ring_color, icon, r=0.62):
    shadow = Circle(radius=r, fill_color=DARK, fill_opacity=0.25,
                    stroke_width=0).move_to([0.07, -0.08, 0])
    disc = Circle(radius=r, fill_color="#FFF6E8", fill_opacity=1,
                  stroke_color=DARK, stroke_width=3.2)
    ring = Circle(radius=r - 0.075, fill_opacity=0,
                  stroke_color=ring_color, stroke_width=6.5)
    icon = icon.copy()
    if icon.width > 1.02:
        icon.scale_to_fit_width(1.02)
    if icon.height > 1.02:
        icon.scale_to_fit_height(1.02)
    icon.move_to([0, 0, 0])
    return VGroup(shadow, disc, ring, icon)


def _icon_decisions():
    bulb, rays = _make_bulb()
    bulb.scale(0.78).move_to([-0.10, 0.10, 0])
    rays.scale(0.78).move_to([-0.10, 0.10, 0])
    grp = VGroup(bulb, rays)
    check_bg = Circle(radius=0.26, fill_color="#2E8B57", fill_opacity=1,
                      stroke_color=DARK, stroke_width=2.5).move_to([0.33, -0.34, 0])
    chk = VGroup(
        Line([0.20, -0.34, 0], [0.295, -0.44, 0], color="#FFF6E8", stroke_width=7),
        Line([0.295, -0.44, 0], [0.46, -0.22, 0], color="#FFF6E8", stroke_width=7),
    )
    grp.add(check_bg, chk)
    return grp


def _icon_strategy():
    c1 = Circle(radius=0.46, fill_color=CORAL, fill_opacity=1, stroke_color=DARK, stroke_width=3)
    c2 = Circle(radius=0.32, fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK, stroke_width=2)
    c3 = Circle(radius=0.17, fill_color=CORAL, fill_opacity=1, stroke_color=DARK, stroke_width=2)
    arrow = Arrow([0.58, 0.58, 0], [0.10, 0.10, 0], buff=0, color=DARK,
                  stroke_width=6, tip_length=0.20)
    f1 = Line([0.58, 0.58, 0], [0.46, 0.70, 0], color=DARK, stroke_width=5)
    f2 = Line([0.58, 0.58, 0], [0.70, 0.46, 0], color=DARK, stroke_width=5)
    return VGroup(c1, c2, c3, arrow, f1, f2)


def _icon_skill():
    rib_l = Polygon([-0.34, 0.46, 0], [-0.10, 0.46, 0], [-0.02, 0.02, 0], [-0.24, 0.0, 0],
                    fill_color=CORAL, fill_opacity=1, stroke_color=DARK, stroke_width=2.5)
    rib_r = Polygon([0.10, 0.46, 0], [0.34, 0.46, 0], [0.24, 0.0, 0], [0.02, 0.02, 0],
                    fill_color=BLUE, fill_opacity=1, stroke_color=DARK, stroke_width=2.5)
    med = Circle(radius=0.36, fill_color=GOLD, fill_opacity=1,
                 stroke_color=DARK, stroke_width=3).move_to([0, -0.16, 0])
    med_in = Circle(radius=0.27, fill_color=GOLD_DARK, fill_opacity=1,
                    stroke_color=DARK, stroke_width=1.5).move_to([0, -0.16, 0])
    star = Star(n=5, outer_radius=0.17, inner_radius=0.07, fill_color="#FFF6E8",
                fill_opacity=1, stroke_width=0).move_to([0, -0.16, 0])
    shine = Arc(radius=0.27, start_angle=105 * DEGREES, angle=60 * DEGREES,
                color=WHITE, stroke_width=3, stroke_opacity=0.75).move_to([0, -0.16, 0])
    return VGroup(rib_l, rib_r, med, med_in, star, shine)


def make_chance_vs_skill_scene(seconds, tracker, cfg):
    import random
    g = VGroup()

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _win(t, a, b, edge=0.30):
        if t <= a or t >= b:
            return 0.0
        if t < a + edge:
            return ease((t - a) / edge)
        if t > b - edge:
            return 1.0 - ease((t - (b - edge)) / edge)
        return 1.0

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    def _seg(t, a, b, va, vb):
        if t <= a:
            return va
        if t >= b:
            return vb
        return va + (vb - va) * ease((t - a) / (b - a))

    def _clamp(x, lo=0.0, hi=1.0):
        return max(lo, min(hi, x))

    # ================= LEFT PANEL: coin flip + blackboard =================
    left_bg = Rectangle(width=8.2, height=8.4, fill_color="#EDE0C6",
                        fill_opacity=1, stroke_width=0).move_to([-4.0, 0.0, 0])
    g.add(left_bg)
    for i in range(12):
        lx = -7.9 + i * 0.66
        g.add(Line([lx, -4.0, 0], [lx, 4.0, 0], color=DARK,
                   stroke_width=1, stroke_opacity=0.045))
    left_glow = Ellipse(width=7.6, height=5.4, fill_color="#FFF6DA",
                        fill_opacity=0.35, stroke_width=0).move_to([-3.6, 0.6, 0])
    g.add(left_glow)

    # blackboard with wooden frame and tray
    bb_cx, bb_cy = -3.66, 0.46
    bb_frame = RoundedRectangle(corner_radius=0.12, width=6.34, height=3.84,
                                fill_color="#8A5A32", fill_opacity=1,
                                stroke_color=DARK, stroke_width=4).move_to([bb_cx, bb_cy, 0])
    bb_frame_hi = RoundedRectangle(corner_radius=0.10, width=6.46, height=3.96,
                                   fill_opacity=0, stroke_color="#5E3C20",
                                   stroke_width=2).move_to([bb_cx, bb_cy, 0])
    bb_slate = RoundedRectangle(corner_radius=0.06, width=6.0, height=3.50,
                                fill_color="#23423C", fill_opacity=1,
                                stroke_color=DARK, stroke_width=2).move_to([bb_cx, bb_cy, 0])
    smudges = VGroup(
        Ellipse(width=2.8, height=1.1, fill_color="#2E544D", fill_opacity=0.55,
                stroke_width=0).move_to([-5.2, 1.55, 0]),
        Ellipse(width=2.4, height=0.9, fill_color="#2E544D", fill_opacity=0.45,
                stroke_width=0).move_to([-2.0, -0.55, 0]),
        Ellipse(width=1.8, height=0.8, fill_color="#2E544D", fill_opacity=0.4,
                stroke_width=0).move_to([-2.9, 1.9, 0]),
    )
    tray_y = bb_cy - 1.93
    tray = RoundedRectangle(corner_radius=0.05, width=5.9, height=0.20,
                            fill_color="#9C6A3C", fill_opacity=1,
                            stroke_color=DARK, stroke_width=2.5).move_to([bb_cx, tray_y, 0])
    eraser = VGroup(
        RoundedRectangle(corner_radius=0.03, width=0.62, height=0.20,
                         fill_color="#D8CFBF", fill_opacity=1, stroke_color=DARK,
                         stroke_width=1.8).move_to([-5.55, tray_y + 0.19, 0]),
        RoundedRectangle(corner_radius=0.03, width=0.62, height=0.09,
                         fill_color="#3E3A35", fill_opacity=1, stroke_color=DARK,
                         stroke_width=1.2).move_to([-5.55, tray_y + 0.335, 0]),
    )
    chalk_a = RoundedRectangle(corner_radius=0.03, width=0.34, height=0.10,
                               fill_color=CHALK, fill_opacity=1, stroke_color=DARK,
                               stroke_width=1.4).move_to([-1.35, tray_y + 0.14, 0]).rotate(-8 * DEGREES)
    chalk_b = RoundedRectangle(corner_radius=0.03, width=0.30, height=0.10,
                               fill_color="#F3D27A", fill_opacity=1, stroke_color=DARK,
                               stroke_width=1.4).move_to([-1.72, tray_y + 0.14, 0]).rotate(6 * DEGREES)
    g.add(bb_frame_hi, bb_frame, bb_slate, smudges, tray, eraser, chalk_a, chalk_b)

    # chalk word CHANCE, written letter by letter
    word = Text("CHANCE", font_size=78, color=CHALK, weight=BOLD)
    word.scale_to_fit_width(4.45)
    word.move_to([bb_cx, bb_cy + 0.62, 0])
    word.rotate(-2.5 * DEGREES)
    glyphs = list(word.submobjects)
    glyph_c = [gl.get_center().copy() for gl in glyphs]
    glyph_w = [gl.width for gl in glyphs]
    for gl in glyphs:
        gl.set_fill(opacity=0.0)
    word_glow = Ellipse(width=5.3, height=1.5, fill_color="#FFF6DA",
                        fill_opacity=0.0, stroke_width=0).move_to([bb_cx, bb_cy + 0.60, 0])
    g.add(word_glow, word)

    # chalk underline: three wavy strokes
    ul_y = bb_cy - 0.14
    uline = VGroup()
    for k in range(3):
        x0 = bb_cx - 2.18 + k * 1.46
        x1 = x0 + 1.42
        pts = []
        for j in range(6):
            u = j / 5.0
            pts.append([x0 + (x1 - x0) * u, ul_y + 0.035 * math.sin(u * math.pi * 2 + k), 0])
        m = VMobject()
        m.set_points_smoothly(pts)
        m.set_color(CHALK).set_stroke(width=6.5, opacity=0.0)
        uline.add(m)
    g.add(uline)

    # chalk chevrons from the coin down to the word
    chevs = VGroup()
    for j in range(3):
        cy_ = bb_cy + 1.58 - j * 0.19
        chevs.add(Line([bb_cx - 0.16, cy_ + 0.10, 0], [bb_cx, cy_, 0], color=CHALK,
                       stroke_width=4, stroke_opacity=0.0),
                  Line([bb_cx + 0.16, cy_ + 0.10, 0], [bb_cx, cy_, 0], color=CHALK,
                       stroke_width=4, stroke_opacity=0.0))
    g.add(chevs)

    # flipping coin above the board (no character)
    coin_home = np.array([bb_cx, 3.10, 0.0])
    coin_h = make_coin(0.35, "heads").move_to(coin_home)
    coin_t = make_coin(0.35, "tails").move_to(coin_home)
    coin_base_w = coin_h.width
    coin_bounce = Ellipse(width=1.5, height=0.16, fill_color=DARK, fill_opacity=0.10,
                          stroke_width=0).move_to([bb_cx, 2.47, 0])
    trails = VGroup(
        Arc(radius=0.56, start_angle=35 * DEGREES, angle=110 * DEGREES, color=GOLD_DARK,
            stroke_width=4, stroke_opacity=0.55).move_to(coin_home),
        Arc(radius=0.76, start_angle=35 * DEGREES, angle=110 * DEGREES, color=GOLD_DARK,
            stroke_width=3, stroke_opacity=0.40).move_to(coin_home),
    )
    sparkles = []
    for (sx, sy, sph, sw) in ((-0.62, 0.36, 0.0, 0.22), (0.66, 0.24, 1.6, 0.18),
                              (-0.50, -0.38, 3.1, 0.16), (0.56, -0.36, 4.4, 0.19),
                              (0.06, 0.62, 2.2, 0.15)):
        st = _star4(sw / 2, color="#FFF2B0")
        st.move_to(coin_home + np.array([sx, sy, 0.0]))
        sparkles.append((st, st.get_center().copy(), sph, sw))
    g.add(coin_bounce, trails, coin_h, coin_t, *[sp[0] for sp in sparkles])

    # chalk stick in hand (updater moves it)
    chalk = VGroup(
        RoundedRectangle(corner_radius=0.035, width=0.40, height=0.13,
                         fill_color=CHALK, fill_opacity=1, stroke_color=DARK,
                         stroke_width=1.5),
        RoundedRectangle(corner_radius=0.02, width=0.13, height=0.12,
                         fill_color="#E9D9A8", fill_opacity=1, stroke_color=DARK,
                         stroke_width=1.2).move_to([0.15, 0, 0]),
    )
    chalk.move_to([-2.05, tray_y + 0.10, 0])
    chalk.rotate(30 * DEGREES)
    g.add(chalk)
    # chalk dust particles from writing
    dust = VGroup()
    for i in range(14):
        d = Circle(radius=0.022, fill_color=CHALK, fill_opacity=0, stroke_width=0)
        dust.add(d)
    g.add(dust)

    # ================= RIGHT PANEL: seminar stage =================
    right_bg = Rectangle(width=8.2, height=8.4, fill_color="#1E505A",
                         fill_opacity=1, stroke_width=0).move_to([4.0, 0.0, 0])
    g.add(right_bg)
    # top curtain valance
    valance = VGroup(
        Rectangle(width=7.2, height=0.52, fill_color="#7A2D36", fill_opacity=1,
                  stroke_color=DARK, stroke_width=2.5).move_to([3.6, 3.80, 0]),
    )
    for i in range(9):
        vx = 0.40 + i * 0.80
        valance.add(Circle(radius=0.40, fill_color="#7A2D36", fill_opacity=1,
                           stroke_color=DARK, stroke_width=2.2).move_to([vx, 3.55, 0]))
        valance.add(Rectangle(width=0.80, height=0.40, fill_color="#7A2D36", fill_opacity=1,
                              stroke_width=0).move_to([vx, 3.57, 0]))
        valance.add(Arc(radius=0.40, start_angle=180 * DEGREES, angle=180 * DEGREES,
                        color=DARK, stroke_width=2.5).move_to([vx, 3.55, 0]))
    g.add(valance)
    # right drape
    drape = VGroup()
    for i in range(3):
        dx = 6.86 + (i % 2) * 0.03
        drape.add(RoundedRectangle(corner_radius=0.18, width=0.42, height=6.9,
                                   fill_color="#7A2D36" if i % 2 == 0 else "#6A2530",
                                   fill_opacity=1, stroke_color=DARK,
                                   stroke_width=2).move_to([dx, -0.15, 0]))
    g.add(drape)
    # sunburst behind speaker
    sun_c = np.array([4.65, 0.45, 0.0])
    sunburst = VGroup()
    for i in range(16):
        a = i * (360.0 / 16) * DEGREES
        sunburst.add(Line([0.95 * math.cos(a), 0.95 * math.sin(a), 0],
                          [2.05 * math.cos(a), 2.05 * math.sin(a), 0],
                          color="#FFF2B0", stroke_width=10, stroke_opacity=0.14))
    sunburst.move_to(sun_c)
    sun_ring = Circle(radius=1.0, fill_opacity=0, stroke_color="#FFF2B0",
                      stroke_width=4, stroke_opacity=0.16).move_to(sun_c)
    g.add(sunburst, sun_ring)
    # spotlight cones + warm glow
    cone1 = Polygon([3.85, 4.15, 0], [5.05, 4.15, 0], [7.10, -2.78, 0], [2.45, -2.78, 0],
                    fill_color="#FFF6DA", fill_opacity=0.11, stroke_width=0)
    cone2 = Polygon([0.30, 4.15, 0], [1.25, 4.15, 0], [2.55, -2.78, 0], [-0.30, -2.78, 0],
                    fill_color="#FFF6DA", fill_opacity=0.07, stroke_width=0)
    speaker_glow = Ellipse(width=5.6, height=4.7, fill_color="#FFF1C9",
                           fill_opacity=0.15, stroke_width=0).move_to([4.65, 0.35, 0])
    g.add(speaker_glow, cone2, cone1)
    # stage floor + rug
    floor = Rectangle(width=7.4, height=1.30, fill_color="#153C44",
                      fill_opacity=1, stroke_width=0).move_to([3.6, -3.43, 0])
    floor_top = Line([0.0, -2.78, 0], [7.2, -2.78, 0], color="#0C2C33", stroke_width=6)
    rug = VGroup(
        Ellipse(width=4.9, height=0.88, fill_color="#D9A441", fill_opacity=1,
                stroke_color=DARK, stroke_width=2.5).move_to([4.65, -2.86, 0]),
        Ellipse(width=4.3, height=0.68, fill_color="#B9822F", fill_opacity=1,
                stroke_color=DARK, stroke_width=1.5).move_to([4.65, -2.86, 0]),
    )
    g.add(floor, floor_top, rug)

    # stage lights on the top edge of the right panel
    lamps = VGroup()
    for lx_ in (1.55, 4.45, 6.30):
        lamps.add(Line([lx_, 4.10, 0], [lx_, 3.72, 0], color=DARK, stroke_width=5))
        lamps.add(Circle(radius=0.16, fill_color="#FFE9A8", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2.5).move_to([lx_, 3.66, 0]))
    g.add(lamps)

    # timeline rail behind the symbol badges
    rail_x = 1.42
    rail = Line([rail_x, 3.02, 0], [rail_x, -1.58, 0], color="#FFF6E8",
                stroke_width=4, stroke_opacity=0.22)
    g.add(rail)

    # symbol badges (appear in narration order)
    sym_decisions = _sym_badge(TEAL, _icon_decisions())
    sym_strategy = _sym_badge(MUSTARD, _icon_strategy())
    sym_skill = _sym_badge(CORAL, _icon_skill())
    sym_defs = [
        (sym_decisions, np.array([rail_x, 2.28, 0.0]), 4.95, 0.0, TEAL),
        (sym_strategy, np.array([rail_x, 0.76, 0.0]), 6.35, 1.7, MUSTARD),
        (sym_skill, np.array([rail_x, -0.80, 0.0]), 7.80, 3.1, CORAL),
    ]
    sym_info = []
    for grp, base, a_t, ph, ring_col in sym_defs:
        grp.move_to(base)
        g.add(grp)
        # pulse ring on appear
        pulse = Circle(radius=0.62, fill_opacity=0, stroke_color=ring_col,
                       stroke_width=6, stroke_opacity=0).move_to(base)
        g.add(pulse)
        sym_info.append((grp, base, grp.width, a_t, ph, pulse))

    # ================= speaker character =================
    CX, CY, S = 4.78, -0.34, 0.94
    char = _make_motivator("happy", S)
    lc = char.get_center().copy()
    piv_l_rel = char._piv_l - lc
    piv_r_rel = char._piv_r - lc
    mouth_local = char._mouth.get_center().copy()
    mouth_rel = mouth_local - lc
    teeth_local = char._teeth.get_center().copy()
    teeth_rel = teeth_local - lc
    char.move_to([CX, CY, 0])
    char_c0 = char.get_center().copy()
    piv_l_base = char_c0 + piv_l_rel
    piv_r_base = char_c0 + piv_r_rel
    mouth_base = char_c0 + mouth_rel
    teeth_base = char_c0 + teeth_rel
    g.add(char)

    # trophy above the speaker
    trophy = make_trophy(1.30)
    trophy_base = np.array([4.78, 2.78, 0.0])
    trophy.move_to(trophy_base)
    trophy_w0 = trophy.width
    trophy.rotate(-5 * DEGREES)
    trophy_pulse = Circle(radius=0.65, fill_opacity=0, stroke_color=GOLD,
                          stroke_width=6, stroke_opacity=0).move_to(trophy_base)
    g.add(trophy, trophy_pulse)
    t_sparkles = []
    for (sx, sy, sph, sw) in ((-0.85, 0.25, 0.0, 0.24), (0.86, 0.18, 1.5, 0.20),
                              (-0.55, 0.78, 3.0, 0.17), (0.52, 0.74, 4.2, 0.19),
                              (0.0, -0.60, 2.1, 0.15)):
        st = _star4(sw / 2, color="#FFF2B0")
        sp = trophy_base + np.array([sx, sy, 0.0])
        st.move_to(sp)
        st.set_opacity(0)
        t_sparkles.append((st, sp, sph, sw))
        g.add(st)

    # audience silhouettes along the bottom of the right panel
    audience = VGroup()
    aud_heads = []
    aud_specs = [(0.85, -3.72, 0.40, 0.0), (1.95, -3.84, 0.36, 0.7),
                 (3.10, -3.78, 0.42, 1.4), (5.95, -3.82, 0.40, 2.1),
                 (6.70, -3.70, 0.36, 2.9)]
    for (ax, ay, ar, aph) in aud_specs:
        ag = VGroup()
        ag.add(Ellipse(width=ar * 3.4, height=ar * 1.8, fill_color="#0E2A31",
                       fill_opacity=1, stroke_width=0).move_to([ax, ay - 0.78, 0]))
        ag.add(Circle(radius=ar, fill_color="#0E2A31", fill_opacity=1,
                      stroke_width=0).move_to([ax, ay, 0]))
        ag.add(Arc(radius=ar * 0.92, start_angle=105 * DEGREES, angle=70 * DEGREES,
                   color="#2E616B", stroke_width=3, stroke_opacity=0.5).move_to([ax, ay, 0]))
        audience.add(ag)
        aud_heads.append((ag, ag.get_center().copy(), aph))
    g.add(audience)

    # confetti (victory, right panel only)
    rng = random.Random(23)
    conf_cols = [MUSTARD, CORAL, TEAL, "#FFF3D8", BLUE, CREAM]
    conf = []
    for i in range(38):
        w = rng.uniform(0.10, 0.20)
        h = rng.uniform(0.05, 0.11)
        piece = Rectangle(width=w, height=h, fill_color=conf_cols[i % len(conf_cols)],
                          fill_opacity=1, stroke_width=0)
        conf.append({
            "m": piece,
            "x0": rng.uniform(0.55, 6.75),
            "t0": rng.uniform(9.05, 10.35),
            "vy": rng.uniform(1.7, 2.8),
            "amp": rng.uniform(0.12, 0.38),
            "fr": rng.uniform(1.2, 2.6),
            "ph": rng.uniform(0.0, 6.28),
            "rot": rng.uniform(-180.0, 180.0),
            "last": 0.0,
        })
        piece.set_opacity(0)
        g.add(piece)

    # divider on top
    divider = Rectangle(width=0.10, height=8.4, fill_color=DARK,
                        fill_opacity=1, stroke_width=0).move_to([0, 0, 0])
    divider_gold = Line([0, -4.1, 0], [0, 4.1, 0], color="#FFF2B0",
                        stroke_width=1.6, stroke_opacity=0.55)
    div_gem = VGroup(
        Square(side_length=0.34, fill_color=MUSTARD, fill_opacity=1,
               stroke_color=DARK, stroke_width=3).rotate(PI / 4).move_to([0, 0, 0]),
        Circle(radius=0.07, fill_color=CREAM, fill_opacity=1, stroke_width=0).move_to([0, 0, 0]),
    )
    g.add(divider, divider_gold, div_gem)

    # ================= animation =================
    st = {"bob": 0.0, "arm_l": 0.0, "arm_r": 0.0, "trail": 0.0,
          "sun": 0.0, "chalk_ang": 30.0}
    tray_pos = np.array([-2.05, tray_y + 0.10, 0.0])
    chev_pos_y = [bb_cy + 1.58 - j * 0.19 for j in range(3)]
    ul_starts = [2.55, 2.71, 2.87]

    def scene_upd(m):
        t = float(tracker.get_value())  # 0..11

        # ---------- LEFT: coin flip ----------
        dim_left = 1.0 - 0.55 * _w(t, 3.92, 4.55)
        coin_cx = coin_home[0]
        coin_cy = coin_home[1] + 0.12 * math.sin(t * 2.5)
        spin = 2.2 * t + 0.15 * math.sin(t * 3.1)
        cyc = math.cos(spin * 2 * math.pi)
        show_heads = cyc >= 0
        squash = max(0.13, abs(cyc))
        for c, visible in ((coin_h, show_heads), (coin_t, not show_heads)):
            c.move_to([coin_cx, coin_cy, 0])
            c.scale_to_fit_width(max(0.035, coin_base_w * squash))
            c.set_opacity((1.0 if visible else 0.0) * dim_left)
        bounce_w = 1.5 * (1.0 - 0.25 * (coin_cy - coin_home[1]) / 0.12)
        coin_bounce.stretch_to_fit_width(max(0.3, bounce_w))
        coin_bounce.move_to([coin_cx, 2.47, 0])
        coin_bounce.set_opacity(0.12 * dim_left)
        trail_ang = 14.0 * math.sin(t * 1.6)
        d_ang = trail_ang - st["trail"]
        for tr in trails:
            tr.rotate(d_ang * DEGREES, about_point=tr.get_center())
        st["trail"] = trail_ang
        for tr in trails:
            tr.move_to([coin_cx, coin_cy, 0])
            tr.set_opacity((0.55 if tr is trails[0] else 0.40) * dim_left
                           * (0.75 + 0.25 * math.sin(t * 5.0)))
        for st_, sp_, sph_, sw_ in sparkles:
            tw = 0.5 + 0.5 * math.sin(t * 6.0 + sph_)
            st_.set_opacity(dim_left * (0.25 + 0.75 * tw))
            st_.scale_to_fit_width(max(0.02, sw_ * (0.45 + 0.55 * tw)))
            st_.move_to(sp_ + UP * 0.04 * math.sin(t * 2.1 + sph_))

        # ---------- LEFT: chalk writing ----------
        word_dim = 1.0 - 0.62 * _w(t, 3.92, 4.55)
        for i, gl in enumerate(glyphs):
            start_i = 0.55 + i * 0.34
            reveal = ease(_clamp((t - start_i) / 0.16))
            gl.set_fill(opacity=reveal * word_dim)
        word_glow.set_opacity((0.10 + 0.05 * math.sin(t * 4.0))
                              * _w(t, 0.8, 1.4) * (1.0 - 0.75 * _w(t, 3.92, 4.55)))
        word.rotate(0)  # keep static
        for k, m_ul in enumerate(uline):
            rv = ease(_clamp((t - ul_starts[k]) / 0.17))
            m_ul.set_stroke(opacity=rv * 0.92 * word_dim)
        for j in range(3):
            cv_op = ease(_clamp((t - (2.95 + j * 0.10)) / 0.16)) * 0.62 * word_dim
            for ln in chevs[2 * j: 2 * j + 2]:
                ln.set_stroke(opacity=cv_op)
        # chalk stick path
        if t < 0.28:
            cpos = tray_pos.copy()
            cang_t = 30.0
            writing = False
        elif t < 0.55:
            u = ease((t - 0.28) / 0.27)
            first = glyph_c[0] + np.array([glyph_w[0] * 0.5 + 0.02, 0.10, 0.0])
            cpos = tray_pos + (first - tray_pos) * u
            cang_t = 30.0 + 22.0 * math.sin(u * math.pi)
            writing = False
        elif t < 2.60:
            idx = min(5, int((t - 0.55) / 0.34))
            frac = ((t - 0.55) / 0.34) - idx
            lx_ = glyph_c[idx][0] - glyph_w[idx] * 0.5 + glyph_w[idx] * _clamp(frac)
            cpos = np.array([lx_ + 0.06, glyph_c[idx][1] + 0.10 + 0.035 * math.sin(t * 24.0), 0.0])
            cang_t = 30.0 + 16.0 * math.sin(t * 23.0)
            writing = True
        elif t < 3.02:
            u = _clamp((t - 2.60) / 0.42)
            cpos = np.array([bb_cx - 2.10 + 4.20 * u, ul_y + 0.12 + 0.03 * math.sin(t * 26.0), 0.0])
            cang_t = 30.0 + 14.0 * math.sin(t * 25.0)
            writing = True
        elif t < 3.42:
            u = ease((t - 3.02) / 0.40)
            start_p = np.array([bb_cx + 2.10, ul_y + 0.12, 0.0])
            cpos = start_p + (tray_pos - start_p) * u
            cang_t = 30.0 - 25.0 * math.sin(u * math.pi)
            writing = False
        else:
            cpos = tray_pos.copy()
            cang_t = 30.0
            writing = False
        d_ca = cang_t - st["chalk_ang"]
        chalk.rotate(d_ca * DEGREES, about_point=chalk.get_center())
        st["chalk_ang"] = cang_t
        chalk.move_to(cpos)
        # dust falls while writing
        dust_on = writing and t < 3.05
        for i, dp in enumerate(dust):
            if not dust_on:
                dp.set_opacity(0.0)
                continue
            phase = (t * 3.6 + i * 0.37) % 1.0
            dx = cpos[0] + math.sin(i * 2.1) * 0.10 + 0.06 * math.sin(phase * 7 + i)
            dy = cpos[1] - 0.10 - phase * 0.55
            dp.move_to([dx, dy, 0])
            dp.set_opacity(0.65 * (1.0 - phase))

        # ---------- RIGHT: sunburst + stage lights ----------
        sun_t = t * 7.0
        d_sun = sun_t - st["sun"]
        sunburst.rotate(d_sun * DEGREES, about_point=sun_c)
        st["sun"] = sun_t
        sunburst.set_opacity(0.9 + 0.1 * math.sin(t * 3.0))
        sun_ring.set_stroke(opacity=0.16 + 0.08 * math.sin(t * 3.0 + 1.0))
        cone1.set_fill(opacity=0.11 + 0.025 * math.sin(t * 2.4))
        speaker_glow.set_opacity(0.15 + 0.03 * math.sin(t * 2.2))
        for ag, abase, aph in aud_heads:
            ag.move_to(abase + UP * 0.035 * math.sin(t * 2.0 + aph))

        # ---------- RIGHT: character speech + gestures ----------
        bob = 0.022 * math.sin(t * 2.2)
        char.shift(UP * (bob - st["bob"]))
        st["bob"] = bob

        # mouth: talk flutter, small closed pauses at sentence breaks
        talk_env = 1.0
        talk_env -= 0.88 * _win(t, 3.86, 4.34, 0.10)
        talk_env -= 0.50 * _win(t, 11.0, 11.4, 0.1)
        flutter = 0.5 + 0.5 * math.sin(t * 19.0)
        mh = 0.115 * S * max(0.16, talk_env * (0.20 + 0.85 * flutter))
        char._mouth.scale_to_fit_height(max(0.015, mh))
        char._mouth.move_to(mouth_base + UP * bob)
        char._teeth.set_opacity(0.85 * talk_env * (0.4 + 0.6 * flutter))
        char._teeth.move_to(teeth_base + UP * bob)

        # arm gestures (left arm points to the badges, right arm lifts for victory)
        al = 0.0
        al = _seg(t, 0.30, 0.70, al, -40.0)
        al = _seg(t, 1.10, 1.55, al, -18.0)
        al = _seg(t, 2.10, 2.55, al, -34.0)
        al = _seg(t, 3.30, 3.80, al, -10.0)
        al = _seg(t, 4.55, 4.95, al, -58.0)
        al = _seg(t, 6.10, 6.40, al, -65.0)
        al = _seg(t, 7.55, 7.84, al, -63.0)
        al = _seg(t, 8.80, 9.30, al, -20.0)
        ar = 0.0
        ar = _seg(t, 0.50, 0.95, ar, 24.0)
        ar = _seg(t, 1.30, 1.70, ar, 10.0)
        ar = _seg(t, 2.40, 2.85, ar, 28.0)
        ar = _seg(t, 3.40, 3.85, ar, 8.0)
        ar = _seg(t, 4.60, 5.05, ar, 16.0)
        ar = _seg(t, 6.10, 6.45, ar, 24.0)
        ar = _seg(t, 7.60, 7.95, ar, 18.0)
        ar = _seg(t, 8.90, 9.25, ar, 86.0)
        ar = _seg(t, 9.80, 10.30, ar, 96.0)
        al += 4.0 * math.sin(t * 7.3) * talk_env
        ar += 4.0 * math.sin(t * 7.3 + 1.1) * talk_env
        d_al = al - st["arm_l"]
        if abs(d_al) > 1e-9:
            char._arm_l_group.rotate(d_al * DEGREES, about_point=piv_l_base + UP * bob)
            st["arm_l"] = al
        d_ar = ar - st["arm_r"]
        if abs(d_ar) > 1e-9:
            char._arm_r_group.rotate(d_ar * DEGREES, about_point=piv_r_base + UP * bob)
            st["arm_r"] = ar

        # ---------- RIGHT: symbol badges in narration order ----------
        for grp, base, w0, a_t, ph, pulse in sym_info:
            u = t - a_t
            if u <= 0:
                grp.set_opacity(0.0)
                grp.move_to(base)
                pulse.set_opacity(0.0)
                continue
            grp.set_opacity(_w(t, a_t, a_t + 0.14))
            pop = max(0.03, min(1.20, _over(t, a_t, a_t + 0.42)))
            wob = 1.0 + 0.03 * math.sin(t * 2.8 + ph)
            grp.scale_to_fit_width(max(0.03, w0 * pop * wob))
            grp.move_to(base + UP * (0.06 * math.sin(t * 2.5 + ph)))
            if 0.0 < u < 0.55:
                pu = u / 0.55
                pulse.scale_to_fit_width(1.24 * (1.0 + 0.95 * ease(pu)))
                pulse.set_opacity((1.0 - pu) * 0.8)
            else:
                pulse.set_opacity(0.0)

        # ---------- RIGHT: trophy for victory ----------
        ta = 9.05
        if t <= ta:
            trophy.set_opacity(0.0)
            trophy.move_to(trophy_base)
            trophy_pulse.set_opacity(0.0)
            for st_, sp_, sph_, sw_ in t_sparkles:
                st_.set_opacity(0.0)
        else:
            trophy.set_opacity(_w(t, ta, ta + 0.14))
            pop = max(0.03, min(1.22, _over(t, ta, ta + 0.46)))
            trophy.scale_to_fit_width(max(0.03, trophy_w0 * pop))
            trophy.move_to(trophy_base + UP * (0.08 * math.sin(t * 3.1)))
            if 0.0 < t - ta < 0.6:
                pu = (t - ta) / 0.6
                trophy_pulse.scale_to_fit_width(1.3 * (1.0 + 1.4 * ease(pu)))
                trophy_pulse.set_opacity((1.0 - pu) * 0.85)
            else:
                trophy_pulse.set_opacity(0.0)
            for st_, sp_, sph_, sw_ in t_sparkles:
                tw = 0.5 + 0.5 * math.sin((t - ta) * 7.0 + sph_)
                st_.set_opacity(_w(t, ta + 0.25, ta + 0.5) * tw)
                st_.scale_to_fit_width(max(0.02, sw_ * (0.45 + 0.55 * tw)))
                st_.move_to(sp_ + UP * 0.05 * math.sin(t * 2.4 + sph_))

        # ---------- RIGHT: confetti ----------
        for cf in conf:
            piece = cf["m"]
            dt_ = t - cf["t0"]
            if dt_ <= 0:
                piece.set_opacity(0.0)
                continue
            y = 4.25 - ((dt_ * cf["vy"]) % 8.0)
            x = cf["x0"] + cf["amp"] * math.sin(cf["fr"] * dt_ + cf["ph"])
            ang = cf["rot"] * dt_
            piece.rotate(ang - cf["last"], about_point=piece.get_center())
            cf["last"] = ang
            piece.move_to([x, y, 0.0])
            piece.set_opacity(_w(dt_, 0.0, 0.12) * (1.0 - 0.8 * _w(y, -3.9, -4.2)))

    g.add_updater(scene_upd)
    return g


# ---- SELFMADE scene: seconds 78-85, self-made speaker (option A) ----
# Full-screen version of concept A:
#   Motivational speaker on a cream wall. Three ability badges pop on a rail,
#   then fly to an arc above his head. A teal ghost mirror shows hidden help
#   (money + 2X, two dice). He turns his head, and the ghost fades.

def _selfmade_rig(ch, S, target):
    lc = ch.get_center().copy()
    piv_l_rel = ch._piv_l - lc
    piv_r_rel = ch._piv_r - lc
    mouth_rel = ch._mouth.get_center().copy() - lc
    teeth_rel = ch._teeth.get_center().copy() - lc
    ch.move_to(target)
    c0 = ch.get_center().copy()
    neck = c0 + mouth_rel - np.array([0.0, 0.28 * S, 0.0])
    return {"char": ch, "c0": c0, "S": S,
            "piv_l": c0 + piv_l_rel, "piv_r": c0 + piv_r_rel,
            "mouth": c0 + mouth_rel, "teeth": c0 + teeth_rel, "neck": neck}


def make_selfmade_scene(seconds, tracker, cfg):
    g = VGroup()

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _win(t, a, b, edge=0.30):
        if t <= a or t >= b:
            return 0.0
        if t < a + edge:
            return ease((t - a) / edge)
        if t > b - edge:
            return 1.0 - ease((t - (b - edge)) / edge)
        return 1.0

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    def _seg(t, a, b, va, vb):
        if t <= a:
            return va
        if t >= b:
            return vb
        return va + (vb - va) * ease((t - a) / (b - a))

    # ---------- background: cream wall + floor ----------
    g.add(Rectangle(width=14.6, height=8.3, fill_color="#EDE0C6", fill_opacity=1,
                    stroke_width=0).move_to([0, 0, 0]))
    for i in range(15):
        lx = -6.3 + i * 0.90
        g.add(Line([lx, -2.78, 0], [lx, 4.05, 0], color=DARK,
                   stroke_width=1, stroke_opacity=0.05))
    g.add(Rectangle(width=14.6, height=1.35, fill_color="#E2D1B2", fill_opacity=1,
                    stroke_width=0).move_to([0, -3.46, 0]))
    g.add(Rectangle(width=14.6, height=0.12, fill_color="#D8C8AC", fill_opacity=1,
                    stroke_width=0).move_to([0, -2.80, 0]))

    # ---------- ghost mirror with hidden help (right) ----------
    mir_c = np.array([3.55, 0.14, 0.0])
    g.add(Ellipse(width=2.86, height=0.26, fill_color=DARK, fill_opacity=0.12,
                  stroke_width=0).move_to([3.55, -2.66, 0]))
    mir_frame = RoundedRectangle(corner_radius=0.22, width=2.62, height=5.70,
                                 fill_color="#1E505A", fill_opacity=0.95,
                                 stroke_color="#0C2C33", stroke_width=4).move_to(mir_c)
    mir_inner = Ellipse(width=2.0, height=3.65, fill_color="#FFF2B0",
                        fill_opacity=0.12, stroke_width=0).move_to(mir_c)
    mir_edge = RoundedRectangle(corner_radius=0.18, width=2.38, height=5.46,
                                fill_opacity=0, stroke_color="#FFF2B0",
                                stroke_width=2, stroke_opacity=0.45).move_to(mir_c)
    g.add(mir_frame, mir_inner, mir_edge)

    mny = make_money(5, 0.82)
    mny.move_to([0, 0, 0])
    b2x = make_2x().scale(0.78).move_to([0, 0.62, 0])
    gm_money = VGroup(mny, b2x)
    gm_money.set_width(1.28)
    gm_money.move_to([3.53, 0.82, 0])
    gm_die1 = make_die(5, 0.74).rotate(-8 * DEGREES).move_to([3.05, -0.90, 0])
    gm_die2 = make_die(2, 0.74).rotate(10 * DEGREES).move_to([4.08, -0.68, 0])
    g.add(gm_money, gm_die1, gm_die2)

    # ---------- speaker ----------
    S = 0.94
    char = _make_motivator("happy", S)
    rig = _selfmade_rig(char, S, np.array([-2.90, -0.34, 0.0]))
    g.add(char)

    # ---------- ability badges: rail on the left, then arc above his head ----------
    badges = []
    badge_defs = [
        (_sym_badge(TEAL, _icon_decisions()), np.array([-6.05, 2.62, 0.0]),
         np.array([-4.25, 2.22, 0.0]), 0.75),
        (_sym_badge(MUSTARD, _icon_strategy()), np.array([-6.05, 1.62, 0.0]),
         np.array([-2.90, 2.56, 0.0]), 1.55),
        (_sym_badge(CORAL, _icon_skill()), np.array([-6.05, 0.62, 0.0]),
         np.array([-1.55, 2.22, 0.0]), 2.35),
    ]
    for grp, p_from, p_to, a_t in badge_defs:
        grp.set_width(0.98)
        grp.move_to(p_from)
        g.add(grp)
        badges.append({"grp": grp, "from": p_from, "to": p_to, "a_t": a_t,
                       "w0": grp.width, "w": grp.width})

    # ================= animation =================
    state = {"bob": 0.0, "al": 0.0, "ar": 0.0, "head": 0.0}

    def _pop_items(items, t):
        for it in items:
            grp, pos, a_t, w0 = it["grp"], it["pos"], it["a_t"], it["w0"]
            if t <= a_t:
                grp.set_opacity(0.0)
                grp.move_to(pos)
                continue
            pop = max(0.03, min(1.20, _over(t, a_t, a_t + 0.40)))
            fade = it["fade"](t) if it["fade"] is not None else 1.0
            grp.set_opacity(_w(t, a_t, a_t + 0.12) * fade)
            want = w0 * pop
            if abs(want - it["w"]) > 1e-6:
                grp.scale(want / max(1e-6, it["w"]))
                it["w"] = grp.width
            grp.move_to(pos)

    def _apply_rig(rig, st, t, al, ar, talk_env, head_ang=0.0, phase=0.0):
        bob = 0.022 * math.sin(t * 2.2 + phase)
        rig["char"].shift(UP * (bob - st["bob"]))
        st["bob"] = bob
        S_ = rig["S"]
        flutter = 0.5 + 0.5 * math.sin(t * 19.0 + phase)
        mh = 0.115 * S_ * max(0.16, talk_env * (0.20 + 0.85 * flutter))
        rig["char"]._mouth.scale_to_fit_height(max(0.012, mh))
        rig["char"]._mouth.move_to(rig["mouth"] + UP * bob)
        rig["char"]._teeth.set_opacity(0.85 * talk_env * (0.4 + 0.6 * flutter))
        rig["char"]._teeth.move_to(rig["teeth"] + UP * bob)
        al += 3.5 * math.sin(t * 7.3 + phase) * talk_env
        ar += 3.5 * math.sin(t * 7.3 + 1.1 + phase) * talk_env
        d_al = al - st["al"]
        if abs(d_al) > 1e-9:
            rig["char"]._arm_l_group.rotate(d_al * DEGREES, about_point=rig["piv_l"] + UP * bob)
            st["al"] = al
        d_ar = ar - st["ar"]
        if abs(d_ar) > 1e-9:
            rig["char"]._arm_r_group.rotate(d_ar * DEGREES, about_point=rig["piv_r"] + UP * bob)
            st["ar"] = ar
        if "head" in st:
            d_h = head_ang - st["head"]
            if abs(d_h) > 1e-9:
                rig["char"]._head_group.rotate(d_h * DEGREES, about_point=rig["neck"] + UP * bob)
                st["head"] = head_ang

    ghost_fade = lambda t: 1.0 - _w(t, 6.78, 7.22)
    items = [
        {"grp": gm_money, "pos": np.array([3.53, 0.82, 0.0]), "a_t": 4.35,
         "w0": gm_money.width, "w": gm_money.width, "fade": ghost_fade},
        {"grp": gm_die1, "pos": np.array([3.05, -0.90, 0.0]), "a_t": 5.25,
         "w0": gm_die1.width, "w": gm_die1.width, "fade": ghost_fade},
        {"grp": gm_die2, "pos": np.array([4.08, -0.68, 0.0]), "a_t": 5.80,
         "w0": gm_die2.width, "w": gm_die2.width, "fade": ghost_fade},
    ]

    def scene_upd(m):
        t = float(tracker.get_value())  # 0..8
        talk_env = 1.0 - 0.8 * _win(t, 7.55, 7.95, 0.12)

        # ghost mirror + hidden help
        ghost_on = _w(t, 4.15, 4.55) * (1.0 - 0.85 * _w(t, 6.78, 7.22))
        mir_inner.set_opacity(0.12 * ghost_on)
        mir_edge.set_stroke(opacity=0.45 * (0.35 + 0.65 * ghost_on))
        _pop_items(items, t)

        # badges: appear on rail, then fly above his head
        for it in badges:
            grp, p_from, p_to, a_t = it["grp"], it["from"], it["to"], it["a_t"]
            if t <= a_t:
                grp.set_opacity(0.0)
                grp.move_to(p_from)
                continue
            fly = _w(t, a_t + 0.85, a_t + 1.40)
            pos = p_from + (p_to - p_from) * fly + UP * (0.16 * math.sin(fly * math.pi))
            pop = max(0.03, min(1.20, _over(t, a_t, a_t + 0.38)))
            want = it["w0"] * pop * (1.0 - 0.34 * fly)
            if abs(want - it["w"]) > 1e-6:
                grp.scale(want / max(1e-6, it["w"]))
                it["w"] = grp.width
            grp.set_opacity(_w(t, a_t, a_t + 0.12))
            grp.move_to(pos + UP * (0.03 * math.sin(t * 2.6 + a_t)))

        al = 0.0
        al = _seg(t, 0.30, 0.70, al, -32.0)
        al = _seg(t, 1.20, 1.60, al, -12.0)
        al = _seg(t, 2.00, 2.40, al, -30.0)
        al = _seg(t, 3.40, 3.80, al, -10.0)
        al = _seg(t, 4.40, 4.80, al, -38.0)
        al = _seg(t, 6.20, 6.60, al, -22.0)
        al = _seg(t, 7.40, 7.80, al, -12.0)
        ar = 0.0
        ar = _seg(t, 0.40, 0.80, ar, 22.0)
        ar = _seg(t, 1.20, 1.60, ar, 8.0)
        ar = _seg(t, 2.00, 2.40, ar, 26.0)
        ar = _seg(t, 3.60, 4.10, ar, -50.0)
        ar = _seg(t, 4.80, 5.20, ar, 10.0)
        ar = _seg(t, 6.30, 6.70, ar, 20.0)
        ar = _seg(t, 7.50, 7.90, ar, 14.0)
        head = 0.0
        head = _seg(t, 6.30, 6.75, head, -16.0)
        head = _seg(t, 7.45, 7.85, head, 0.0)
        _apply_rig(rig, state, t, al, ar, talk_env, head_ang=head, phase=0.0)

    g.add_updater(scene_upd)
    return g

# ---- BERKELEY scene: seconds 86-94, UC Berkeley researchers run an experiment ----
# Campus backdrop (Sather Tower + hall with a "UC Berkeley" sign). Three
# researchers in lab coats stand behind a lab table. A question bubble pops,
# flies into a Monopoly board on the table, a lightbulb pops, dice drop and
# a clipboard checklist ticks.

BERKELEY_BLUE = "#24456F"
BERKELEY_GOLD = "#E8B33F"


def _arc_cap(cx, cy, r, a0, a1, color, edge=DARK, sw=2.0, steps=18):
    pts = []
    for i in range(steps + 1):
        th = (a0 + (a1 - a0) * i / steps) * DEGREES
        pts.append([cx + r * math.cos(th), cy + r * math.sin(th), 0])
    return Polygon(*pts, fill_color=color, fill_opacity=1,
                   stroke_color=edge, stroke_width=sw)


def _make_scientist(kind=0, scale=1.0):
    g = VGroup()
    s = scale
    sl = 2.4 * s
    skin = PEACH if kind != 2 else PEACH_2
    hair_col = "#3B2C1E" if kind != 2 else "#9AA0A6"
    shirt = [CORAL, TEAL, BLUE][kind % 3]
    coat = "#F8F4EA"
    coat_shade = "#E4DCCB"
    trouser = "#3A4252"

    shadow = Ellipse(width=1.9 * s, height=0.22 * s, fill_color=DARK,
                     fill_opacity=0.13, stroke_width=0).move_to([0, -2.78 * s, 0])
    leg_l = Polygon([-0.42 * s, -0.46 * s, 0], [-0.03 * s, -0.46 * s, 0],
                    [-0.08 * s, -2.44 * s, 0], [-0.34 * s, -2.44 * s, 0],
                    fill_color=trouser, fill_opacity=1, stroke_color=DARK, stroke_width=sl)
    leg_r = Polygon([0.03 * s, -0.46 * s, 0], [0.42 * s, -0.46 * s, 0],
                    [0.34 * s, -2.44 * s, 0], [0.08 * s, -2.44 * s, 0],
                    fill_color=trouser, fill_opacity=1, stroke_color=DARK, stroke_width=sl)
    shoe_l = RoundedRectangle(corner_radius=0.07 * s, width=0.54 * s, height=0.24 * s,
                              fill_color="#26201A", fill_opacity=1, stroke_color=DARK,
                              stroke_width=2 * s).move_to([-0.27 * s, -2.60 * s, 0])
    shoe_r = RoundedRectangle(corner_radius=0.07 * s, width=0.54 * s, height=0.24 * s,
                              fill_color="#26201A", fill_opacity=1, stroke_color=DARK,
                              stroke_width=2 * s).move_to([0.27 * s, -2.60 * s, 0])

    coat_body = RoundedRectangle(corner_radius=0.14 * s, width=1.18 * s, height=1.64 * s,
                                 fill_color=coat, fill_opacity=1, stroke_color=DARK,
                                 stroke_width=sl).move_to([0, 0.24 * s, 0])
    shirt_v = Polygon([-0.20 * s, 1.02 * s, 0], [0.20 * s, 1.02 * s, 0],
                      [0, 0.42 * s, 0], fill_color=shirt, fill_opacity=1,
                      stroke_color=DARK, stroke_width=1.5 * s)
    lap_l = Polygon([-0.44 * s, 0.99 * s, 0], [-0.13 * s, 0.99 * s, 0],
                    [0, 0.42 * s, 0], [-0.28 * s, 0.54 * s, 0],
                    fill_color=coat_shade, fill_opacity=1, stroke_color=DARK,
                    stroke_width=1.6 * s)
    lap_r = Polygon([0.13 * s, 0.99 * s, 0], [0.44 * s, 0.99 * s, 0],
                    [0.28 * s, 0.54 * s, 0], [0, 0.42 * s, 0],
                    fill_color=coat_shade, fill_opacity=1, stroke_color=DARK,
                    stroke_width=1.6 * s)
    collar_l = Polygon([-0.20 * s, 1.02 * s, 0], [-0.03 * s, 1.02 * s, 0],
                       [-0.10 * s, 0.88 * s, 0],
                       fill_color="#FFFDF4", fill_opacity=1, stroke_color=DARK,
                       stroke_width=1.3 * s)
    collar_r = Polygon([0.03 * s, 1.02 * s, 0], [0.20 * s, 1.02 * s, 0],
                       [0.10 * s, 0.88 * s, 0],
                       fill_color="#FFFDF4", fill_opacity=1, stroke_color=DARK,
                       stroke_width=1.3 * s)
    buttons = VGroup(*[
        Circle(radius=0.04 * s, fill_color=coat_shade, fill_opacity=1,
               stroke_color=DARK, stroke_width=1.2 * s).move_to([0.04 * s, (0.02 - i * 0.28) * s, 0])
        for i in range(2)])
    pocket = RoundedRectangle(corner_radius=0.03 * s, width=0.27 * s, height=0.21 * s,
                              fill_color="#F1EBDC", fill_opacity=1, stroke_color=DARK,
                              stroke_width=1.4 * s).move_to([0.30 * s, 0.30 * s, 0])
    pen_a = Line([0.24 * s, 0.30 * s, 0], [0.21 * s, 0.47 * s, 0],
                 color=CORAL, stroke_width=3.5 * s)
    pen_b = Line([0.32 * s, 0.30 * s, 0], [0.35 * s, 0.46 * s, 0],
                 color=BLUE, stroke_width=3.5 * s)
    badge = RoundedRectangle(corner_radius=0.03 * s, width=0.19 * s, height=0.25 * s,
                             fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK,
                             stroke_width=1.5 * s).move_to([-0.32 * s, 0.56 * s, 0])
    badge_top = Rectangle(width=0.19 * s, height=0.06 * s, fill_color=MUSTARD,
                          fill_opacity=1, stroke_width=0).move_to([-0.32 * s, 0.65 * s, 0])
    neck = Rectangle(width=0.22 * s, height=0.16 * s, fill_color=skin,
                     fill_opacity=1, stroke_color=DARK,
                     stroke_width=2 * s).move_to([0, 1.04 * s, 0])

    head = Circle(radius=0.60 * s, fill_color=skin, fill_opacity=1,
                  stroke_color=DARK, stroke_width=3.2 * s).move_to([0, 1.54 * s, 0])
    ear_l = Circle(radius=0.13 * s, fill_color=skin, fill_opacity=1,
                   stroke_color=DARK, stroke_width=2.2 * s).move_to([-0.585 * s, 1.54 * s, 0])
    ear_r = ear_l.copy().move_to([0.585 * s, 1.54 * s, 0])

    hair_parts = VGroup()
    if kind == 0:
        hair_parts.add(Circle(radius=0.27 * s, fill_color=hair_col, fill_opacity=1,
                              stroke_color=DARK, stroke_width=2 * s).move_to([0, 2.24 * s, 0]))
        hair_parts.add(_arc_cap(0, 1.56 * s, 0.63 * s, 172, 8, hair_col, sw=2 * s))
    elif kind == 1:
        hair_parts.add(_arc_cap(0, 1.56 * s, 0.65 * s, 175, 5, hair_col, sw=2 * s))
        for hx, hy, hr in ((-0.28, 2.10, 0.16), (0.02, 2.22, 0.17), (0.30, 2.08, 0.15)):
            hair_parts.add(Circle(radius=hr * s, fill_color=hair_col, fill_opacity=1,
                                  stroke_color=DARK, stroke_width=2 * s).move_to([hx * s, hy * s, 0]))
    else:
        hair_parts.add(Ellipse(width=0.18 * s, height=0.30 * s, fill_color=hair_col,
                               fill_opacity=1, stroke_color=DARK,
                               stroke_width=2 * s).move_to([-0.56 * s, 1.64 * s, 0]))
        hair_parts.add(Ellipse(width=0.18 * s, height=0.30 * s, fill_color=hair_col,
                               fill_opacity=1, stroke_color=DARK,
                               stroke_width=2 * s).move_to([0.56 * s, 1.64 * s, 0]))

    eb_l = Line([-0.34 * s, 1.76 * s, 0], [-0.12 * s, 1.80 * s, 0],
                color=DARK, stroke_width=3.5 * s)
    eb_r = Line([0.12 * s, 1.80 * s, 0], [0.34 * s, 1.76 * s, 0],
                color=DARK, stroke_width=3.5 * s)
    eye_l = Ellipse(width=0.19 * s, height=0.23 * s, fill_color="#FFFDF8", fill_opacity=1,
                    stroke_color=DARK, stroke_width=1.5 * s).move_to([-0.22 * s, 1.60 * s, 0])
    eye_r = Ellipse(width=0.19 * s, height=0.23 * s, fill_color="#FFFDF8", fill_opacity=1,
                    stroke_color=DARK, stroke_width=1.5 * s).move_to([0.22 * s, 1.60 * s, 0])
    pup_l = Circle(radius=0.05 * s, fill_color=DARK, fill_opacity=1,
                   stroke_width=0).move_to([-0.21 * s, 1.59 * s, 0])
    pup_r = Circle(radius=0.05 * s, fill_color=DARK, fill_opacity=1,
                   stroke_width=0).move_to([0.21 * s, 1.59 * s, 0])
    glass_parts = VGroup()
    lenses = []
    if kind in (0, 2):
        for gx in (-0.22, 0.22):
            lens = Circle(radius=0.25 * s, fill_opacity=0, stroke_color=DARK,
                          stroke_width=3 * s).move_to([gx * s, 1.60 * s, 0])
            lenses.append(lens)
            glass_parts.add(lens)
        glass_parts.add(Line([-0.02 * s, 1.62 * s, 0], [0.02 * s, 1.62 * s, 0],
                             color=DARK, stroke_width=3 * s))
        glass_parts.add(Line([-0.46 * s, 1.62 * s, 0], [-0.58 * s, 1.60 * s, 0],
                             color=DARK, stroke_width=3 * s))
        glass_parts.add(Line([0.46 * s, 1.62 * s, 0], [0.58 * s, 1.60 * s, 0],
                             color=DARK, stroke_width=3 * s))
    nose = Polygon([0, 1.52 * s, 0], [-0.05 * s, 1.42 * s, 0], [0.05 * s, 1.42 * s, 0],
                   fill_color=skin, fill_opacity=1, stroke_color=DARK,
                   stroke_width=1.8 * s)
    mouth = Arc(radius=0.14 * s, start_angle=200 * DEGREES, angle=140 * DEGREES,
                color=DARK, stroke_width=3.2 * s).move_to([0, 1.27 * s, 0])
    mustache = VGroup()
    if kind == 2:
        mustache.add(Ellipse(width=0.17 * s, height=0.07 * s, fill_color=hair_col,
                             fill_opacity=1, stroke_color=DARK, stroke_width=1.2 * s).move_to([-0.09 * s, 1.38 * s, 0]))
        mustache.add(Ellipse(width=0.17 * s, height=0.07 * s, fill_color=hair_col,
                             fill_opacity=1, stroke_color=DARK, stroke_width=1.2 * s).move_to([0.09 * s, 1.38 * s, 0]))

    head_group = VGroup(head, ear_l, ear_r, hair_parts, eb_l, eb_r, eye_l, eye_r,
                        pup_l, pup_r, glass_parts, nose, mouth, mustache)

    def sleeve(sh, el, hp):
        grp = VGroup()
        grp.add(Line(sh, el, color=DARK, stroke_width=22 * s),
                Line(el, hp, color=DARK, stroke_width=22 * s))
        grp.add(Line(sh, el, color=coat, stroke_width=16 * s),
                Line(el, hp, color=coat, stroke_width=16 * s))
        d = np.array(hp) - np.array(el)
        dn = d / (np.linalg.norm(d) + 1e-9)
        cuff_c = np.array(hp) - dn * 0.17 * s
        perp = np.array([-dn[1], dn[0], 0.0])
        grp.add(Line(cuff_c - perp * 0.10 * s, cuff_c + perp * 0.10 * s,
                     color=coat_shade, stroke_width=5 * s))
        hand_c = np.array(hp) + dn * 0.05 * s
        hand = Circle(radius=0.115 * s, fill_color=skin, fill_opacity=1,
                      stroke_color=DARK, stroke_width=2.2 * s).move_to(hand_c)
        thumb = Circle(radius=0.055 * s, fill_color=skin, fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.8 * s).move_to(
            hand_c + perp * 0.10 * s + dn * 0.02 * s)
        grp.add(hand, thumb)
        grp.add(Circle(radius=0.075 * s, fill_color=coat_shade, fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.8 * s).move_to(el))
        return grp

    piv_r = np.array([0.50 * s, 0.80 * s, 0.0])
    piv_l = np.array([-0.50 * s, 0.80 * s, 0.0])
    arm_r = sleeve((0.50 * s, 0.80 * s, 0), (0.86 * s, 0.28 * s, 0), (1.06 * s, -0.28 * s, 0))
    arm_l = sleeve((-0.50 * s, 0.80 * s, 0), (-0.86 * s, 0.28 * s, 0), (-1.06 * s, -0.28 * s, 0))
    sh_l = Circle(radius=0.09 * s, fill_color=coat_shade, fill_opacity=1,
                  stroke_color=DARK, stroke_width=1.8 * s).move_to(piv_l)
    sh_r = Circle(radius=0.09 * s, fill_color=coat_shade, fill_opacity=1,
                  stroke_color=DARK, stroke_width=1.8 * s).move_to(piv_r)

    g.add(shadow, leg_l, leg_r, shoe_l, shoe_r, coat_body, shirt_v, lap_l, lap_r,
          collar_l, collar_r, buttons, pocket, pen_a, pen_b, badge, badge_top, neck,
          head_group, arm_l, arm_r, sh_l, sh_r)
    g._head_group = head_group
    g._arm_l_group = arm_l
    g._arm_r_group = arm_r
    g._piv_l = piv_l
    g._piv_r = piv_r
    g._fade_parts = [(shadow, 0.13)] + [(ln, 0.0) for ln in lenses]
    return g


def make_berkeley_scene(seconds, tracker, cfg):
    g = VGroup()

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    def _seg(t, a, b, va, vb):
        if t <= a:
            return va
        if t >= b:
            return vb
        return va + (vb - va) * ease((t - a) / (b - a))

    # ---------- background: cream wall + floor ----------
    g.add(Rectangle(width=14.6, height=8.3, fill_color="#EFE6D2", fill_opacity=1,
                    stroke_width=0).move_to([0, 0, 0]))
    for i in range(15):
        lx = -6.3 + i * 0.90
        g.add(Line([lx, -2.78, 0], [lx, 4.05, 0], color=DARK,
                   stroke_width=1, stroke_opacity=0.045))
    g.add(Rectangle(width=14.6, height=1.35, fill_color="#DECDAE", fill_opacity=1,
                    stroke_width=0).move_to([0, -3.46, 0]))
    g.add(Rectangle(width=14.6, height=0.12, fill_color="#D2C1A2", fill_opacity=1,
                    stroke_width=0).move_to([0, -2.80, 0]))

    # ---------- campus backdrop: hall (left) + Sather Tower (right) ----------
    campus = VGroup()
    hall_cx = -5.35
    campus.add(Rectangle(width=3.20, height=0.15, fill_color="#D9CCB2", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2).move_to([hall_cx, -2.725, 0]))
    campus.add(Rectangle(width=2.92, height=0.14, fill_color="#E4D8C0", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2).move_to([hall_cx, -2.585, 0]))
    campus.add(Rectangle(width=2.70, height=1.52, fill_color="#EDE3CC", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2.5).move_to([hall_cx, -1.75, 0]))
    campus.add(Rectangle(width=0.44, height=0.88, fill_color=BERKELEY_BLUE, fill_opacity=1,
                         stroke_color=DARK, stroke_width=1.8).move_to([hall_cx, -1.93, 0]))
    for off in (-0.99, -0.33, 0.33, 0.99):
        campus.add(Rectangle(width=0.20, height=1.28, fill_color="#F6EFDD", fill_opacity=1,
                             stroke_color=DARK, stroke_width=1.8).move_to([hall_cx + off, -1.73, 0]))
        campus.add(Rectangle(width=0.30, height=0.10, fill_color="#EFE6D2", fill_opacity=1,
                             stroke_color=DARK, stroke_width=1.6).move_to([hall_cx + off, -1.06, 0]))
        campus.add(Rectangle(width=0.30, height=0.09, fill_color="#EFE6D2", fill_opacity=1,
                             stroke_color=DARK, stroke_width=1.6).move_to([hall_cx + off, -2.40, 0]))
    campus.add(Rectangle(width=2.94, height=0.20, fill_color="#D8C8A8", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2).move_to([hall_cx, -0.91, 0]))
    campus.add(Polygon([hall_cx - 1.54, -0.81, 0], [hall_cx + 1.54, -0.81, 0],
                       [hall_cx, -0.02, 0], fill_color="#E8DCC3", fill_opacity=1,
                       stroke_color=DARK, stroke_width=2.5))
    campus.add(Circle(radius=0.11, fill_color=BERKELEY_GOLD, fill_opacity=1,
                      stroke_color=DARK, stroke_width=1.5).move_to([hall_cx, -0.52, 0]))

    tx = 5.20
    campus.add(Rectangle(width=1.50, height=0.22, fill_color="#E4D8C0", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2.5).move_to([tx, -2.67, 0]))
    campus.add(Polygon([tx - 0.62, -2.56, 0], [tx + 0.62, -2.56, 0],
                       [tx + 0.52, -0.35, 0], [tx - 0.52, -0.35, 0],
                       fill_color=BERKELEY_BLUE, fill_opacity=1, stroke_color=DARK, stroke_width=2.5))
    campus.add(Polygon([tx - 0.48, -0.35, 0], [tx + 0.48, -0.35, 0],
                       [tx + 0.42, 1.48, 0], [tx - 0.42, 1.48, 0],
                       fill_color="#2C5182", fill_opacity=1, stroke_color=DARK, stroke_width=2.5))
    for wy in (-2.12, -1.52):
        for wx in (-0.22, 0.22):
            campus.add(RoundedRectangle(corner_radius=0.05, width=0.15, height=0.30,
                                        fill_color="#F6EFDD", fill_opacity=1, stroke_color=DARK,
                                        stroke_width=1.2).move_to([tx + wx, wy, 0]))
    campus.add(Circle(radius=0.30, fill_color="#F6EFDD", fill_opacity=1,
                      stroke_color=DARK, stroke_width=2.5).move_to([tx, 0.72, 0]))
    campus.add(Line([tx, 0.72, 0], [tx, 0.92, 0], color=DARK, stroke_width=3))
    campus.add(Line([tx, 0.72, 0], [tx + 0.15, 0.66, 0], color=DARK, stroke_width=3))
    campus.add(Rectangle(width=1.12, height=0.14, fill_color="#D8C8A8", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2).move_to([tx, 1.54, 0]))
    campus.add(Rectangle(width=0.92, height=0.56, fill_color=BERKELEY_BLUE, fill_opacity=1,
                         stroke_color=DARK, stroke_width=2.5).move_to([tx, 1.89, 0]))
    for wx in (-0.26, 0.0, 0.26):
        campus.add(RoundedRectangle(corner_radius=0.08, width=0.17, height=0.36,
                                    fill_color="#F6EFDD", fill_opacity=1, stroke_color=DARK,
                                    stroke_width=1.4).move_to([tx + wx, 1.89, 0]))
    campus.add(Rectangle(width=1.08, height=0.12, fill_color="#D8C8A8", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2).move_to([tx, 2.23, 0]))
    campus.add(Polygon([tx - 0.42, 2.29, 0], [tx + 0.42, 2.29, 0], [tx, 3.25, 0],
                       fill_color=BERKELEY_GOLD, fill_opacity=1, stroke_color=DARK, stroke_width=2.5))
    campus.add(Circle(radius=0.07, fill_color=BERKELEY_GOLD, fill_opacity=1,
                      stroke_color=DARK, stroke_width=1.5).move_to([tx, 3.32, 0]))
    for trx, trs in ((3.42, 1.0), (6.42, 0.9)):
        campus.add(Rectangle(width=0.14 * trs, height=0.48 * trs, fill_color="#8A5A33",
                             fill_opacity=1, stroke_color=DARK, stroke_width=2).move_to(
            [trx, -2.78 + 0.24 * trs, 0]))
        campus.add(Circle(radius=0.38 * trs, fill_color="#7FA07A", fill_opacity=1,
                          stroke_color=DARK, stroke_width=2).move_to([trx, -2.78 + 0.86 * trs, 0]))
        campus.add(Circle(radius=0.28 * trs, fill_color="#7FA07A", fill_opacity=1,
                          stroke_color=DARK, stroke_width=2).move_to([trx - 0.26 * trs, -2.78 + 0.68 * trs, 0]))
        campus.add(Circle(radius=0.26 * trs, fill_color="#7FA07A", fill_opacity=1,
                          stroke_color=DARK, stroke_width=2).move_to([trx + 0.26 * trs, -2.78 + 0.66 * trs, 0]))

    sign_grp = VGroup()
    sign_grp.add(RoundedRectangle(corner_radius=0.12, width=3.0, height=0.62,
                                  fill_color=BERKELEY_GOLD, fill_opacity=1,
                                  stroke_color=DARK, stroke_width=3).move_to([hall_cx, 0.60, 0]))
    sign_grp.add(Text("UC Berkeley", font_size=26, color=DARK, weight=BOLD).move_to([hall_cx, 0.60, 0]))
    sign_w0 = sign_grp.width
    sign_pos = np.array([hall_cx, 0.60, 0.0])
    g.add(campus, sign_grp)

    # ---------- three researchers behind the table ----------
    S = 0.78
    scis = []
    for kind, sx, a_t, phase in ((0, -2.95, 1.50, 0.4),
                                 (1, -0.45, 1.75, 1.9),
                                 (2, 2.05, 2.00, 3.1)):
        ch = _make_scientist(kind, S)
        lc0 = ch.get_center().copy()
        piv_l_rel = ch._piv_l - lc0
        piv_r_rel = ch._piv_r - lc0
        hc_rel = ch._head_group.get_center().copy() - lc0
        ch.move_to([sx, 0.0, 0.0])
        ch.shift(UP * (-2.86 - ch.get_bottom()[1]))
        c0 = ch.get_center().copy()
        rig = {"char": ch, "piv_l": c0 + piv_l_rel, "piv_r": c0 + piv_r_rel,
               "neck": c0 + hc_rel + DOWN * (0.46 * S),
               "al": 0.0, "ar": 0.0, "head": 0.0, "bob": 0.0, "rise": 0.0}
        g.add(ch)
        scis.append({"kind": kind, "rig": rig, "a_t": a_t, "phase": phase})

    # ---------- lab table ----------
    table = VGroup()
    table.add(Rectangle(width=6.9, height=0.42, fill_color="#85582F", fill_opacity=1,
                        stroke_color=DARK, stroke_width=2.5).move_to([-0.45, -1.97, 0]))
    table.add(Rectangle(width=0.20, height=0.66, fill_color="#85582F", fill_opacity=1,
                        stroke_color=DARK, stroke_width=2.5).move_to([-3.45, -2.47, 0]))
    table.add(Rectangle(width=0.20, height=0.66, fill_color="#85582F", fill_opacity=1,
                        stroke_color=DARK, stroke_width=2.5).move_to([2.55, -2.47, 0]))
    table.add(RoundedRectangle(corner_radius=0.08, width=6.8, height=0.28,
                               fill_color="#A9764A", fill_opacity=1, stroke_color=DARK,
                               stroke_width=3).move_to([-0.45, -1.66, 0]))
    table_c0 = table.get_center().copy()
    g.add(table)

    # ---------- Monopoly board, money, dice ----------
    board = make_board(0.60)
    board.move_to([-0.45, -0.66, 0])
    board_w0 = board.width
    g.add(board)
    money_sm = make_money(3, 0.72)
    money_sm.move_to([-1.22, -1.16, 0])
    money_w0 = money_sm.width
    g.add(money_sm)
    die1 = make_die(5, 0.40).rotate(-8 * DEGREES).move_to([0.16, -1.06, 0])
    die2 = make_die(2, 0.40).rotate(10 * DEGREES).move_to([0.56, -1.26, 0])
    die1_pos = np.array([0.16, -1.06, 0.0])
    die2_pos = np.array([0.56, -1.26, 0.0])
    g.add(die1, die2)

    # ---------- clipboard with three checklist rows ----------
    clip = VGroup()
    clip.add(RoundedRectangle(corner_radius=0.10, width=1.24, height=1.68,
                              fill_color="#B07A45", fill_opacity=1, stroke_color=DARK,
                              stroke_width=3))
    clip.add(Rectangle(width=1.04, height=1.40, fill_color="#FFFDF4", fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.5).move_to([0, -0.04, 0]))
    clip.add(RoundedRectangle(corner_radius=0.06, width=0.52, height=0.24,
                              fill_color="#8A8F96", fill_opacity=1, stroke_color=DARK,
                              stroke_width=2).move_to([0, 0.80, 0]))
    clip.add(Circle(radius=0.055, fill_color="#D8DDE0", fill_opacity=1,
                    stroke_color=DARK, stroke_width=1.5).move_to([0, 0.84, 0]))
    rows_y = (0.36, -0.08, -0.52)
    for ry in rows_y:
        clip.add(Square(side_length=0.18, fill_color="#FFFFFF", fill_opacity=1,
                        stroke_color=DARK, stroke_width=2).move_to([-0.36, ry, 0]))
        clip.add(Line([-0.18, ry + 0.045, 0], [0.40, ry + 0.045, 0],
                      color="#7B7468", stroke_width=5))
        clip.add(Line([-0.18, ry - 0.045, 0], [0.16, ry - 0.045, 0],
                      color="#7B7468", stroke_width=5))
    clip.rotate(-3 * DEGREES)
    clip_c1 = clip.get_center().copy()
    clip_base = np.array([-4.82, -0.68, 0.0])
    clip_shift = clip_base - clip_c1
    clip.shift(clip_shift)
    g.add(clip)
    checks = []
    check_times = (4.60, 5.50, 6.40)
    for ry in rows_y:
        chk = VGroup(
            Line([-0.42, ry + 0.01, 0], [-0.365, ry - 0.055, 0], color="#2E8B57", stroke_width=6),
            Line([-0.365, ry - 0.055, 0], [-0.275, ry + 0.08, 0], color="#2E8B57", stroke_width=6),
        )
        chk.rotate(-3 * DEGREES)
        chk.shift(clip_shift)
        g.add(chk)
        checks.append(chk)
    chk_w0 = [c.width for c in checks]

    # ---------- question bubble ----------
    qb_pos = np.array([-0.25, 2.66, 0.0])
    qb = VGroup()
    qb.add(RoundedRectangle(corner_radius=0.52, width=1.44, height=1.08,
                            fill_color="#FFF6E8", fill_opacity=1, stroke_color=DARK,
                            stroke_width=3.2).move_to(qb_pos))
    qb.add(Text("?", font_size=64, color=BERKELEY_BLUE, weight=BOLD).move_to(qb_pos + DOWN * 0.03))
    q_w0 = qb.width
    g.add(qb)
    qtail1 = Circle(radius=0.17, fill_color="#FFF6E8", fill_opacity=1,
                    stroke_color=DARK, stroke_width=3).move_to([0.15, 1.86, 0])
    qtail2 = Circle(radius=0.09, fill_color="#FFF6E8", fill_opacity=1,
                    stroke_color=DARK, stroke_width=2.5).move_to([0.33, 1.58, 0])
    g.add(qtail1, qtail2)

    # ---------- lightbulb ----------
    bulb_v, bulb_rays = _make_bulb()
    bulb_grp = VGroup(bulb_v, bulb_rays)
    bulb_grp.set_width(0.86)
    bulb_w0 = bulb_grp.width
    bulb_pos = np.array([-0.45, 1.70, 0.0])
    bulb_grp.move_to(bulb_pos)
    g.add(bulb_grp)

    # ---------- sparkles around the board ----------
    sparks = VGroup()
    for i in range(6):
        st = _star4(r=0.11, color=BERKELEY_GOLD)
        sparks.add(st)
    g.add(sparks)

    st_board = {"w": board_w0}
    st_sign = {"w": sign_w0}
    st_qb = {"w": q_w0}
    st_bulb = {"w": bulb_w0}
    st_money = {"w": money_w0}
    st_chk = [w for w in chk_w0]

    def _drop_off(t, a, dur=0.52):
        u = (t - a) / dur
        if u <= 0:
            return None
        if u >= 1:
            return 0.0
        if u < 0.72:
            return 1.35 * (1 - ease(u / 0.72))
        return 0.17 * math.sin((u - 0.72) / 0.28 * math.pi)

    def scene_upd(m):
        t = float(tracker.get_value())

        # campus fade in, sign pop
        campus.set_opacity(_w(t, 0.05, 0.62))
        sign_grp.set_opacity(_w(t, 0.48, 0.62))
        if t <= 0.48:
            sign_grp.move_to(sign_pos)
        else:
            pop = max(0.03, min(1.14, _over(t, 0.48, 0.86)))
            want = sign_w0 * pop
            if abs(want - st_sign["w"]) > 1e-6:
                sign_grp.scale(want / max(1e-6, st_sign["w"]))
                st_sign["w"] = sign_grp.width
            sign_grp.move_to(sign_pos)

        # researchers
        for sc in scis:
            rig = sc["rig"]
            ch = rig["char"]
            a_t = sc["a_t"]
            if t <= a_t:
                ch.set_opacity(0.0)
                continue
            vis = _w(t, a_t, a_t + 0.32)
            ch.set_opacity(vis)
            for mob, op in ch._fade_parts:
                mob.set_fill(opacity=op * vis)
            rise = -0.30 * (1.0 - _w(t, a_t, a_t + 0.36))
            if abs(rise - rig["rise"]) > 1e-9:
                ch.shift(UP * (rise - rig["rise"]))
                rig["rise"] = rise
            bob = 0.02 * math.sin(t * 2.1 + sc["phase"])
            if abs(bob - rig["bob"]) > 1e-9:
                ch.shift(UP * (bob - rig["bob"]))
                rig["bob"] = bob
            if sc["kind"] == 0:
                al_t = _seg(t, a_t + 0.55, a_t + 1.10, 0.0, -68.0) + 5.0 * math.sin(t * 6.4) * _w(t, a_t + 1.10, a_t + 1.45)
                ar_t = _seg(t, a_t + 1.35, a_t + 1.85, 0.0, 34.0) + 4.0 * math.sin(t * 5.8 + 1.0) * _w(t, a_t + 1.85, a_t + 2.20)
            elif sc["kind"] == 1:
                al_t = _seg(t, a_t + 0.45, a_t + 0.95, 0.0, -26.0)
                ar_t = _seg(t, a_t + 0.70, a_t + 1.20, 0.0, 72.0) + 6.0 * math.sin(t * 6.6) * _w(t, a_t + 1.20, a_t + 1.55)
            else:
                al_t = _seg(t, a_t + 0.60, a_t + 1.10, 0.0, -72.0) + 5.0 * math.sin(t * 6.2 + 1.3) * _w(t, a_t + 1.10, a_t + 1.45)
                ar_t = _seg(t, a_t + 0.40, a_t + 0.90, 0.0, 10.0)
            head_t = 3.5 * math.sin(t * 1.7 + sc["phase"]) * _w(t, a_t + 0.40, a_t + 1.00)
            d_al = al_t - rig["al"]
            if abs(d_al) > 1e-9:
                ch._arm_l_group.rotate(d_al * DEGREES,
                                       about_point=rig["piv_l"] + UP * (rig["bob"] + rig["rise"]))
                rig["al"] = al_t
            d_ar = ar_t - rig["ar"]
            if abs(d_ar) > 1e-9:
                ch._arm_r_group.rotate(d_ar * DEGREES,
                                       about_point=rig["piv_r"] + UP * (rig["bob"] + rig["rise"]))
                rig["ar"] = ar_t
            d_h = head_t - rig["head"]
            if abs(d_h) > 1e-9:
                ch._head_group.rotate(d_h * DEGREES,
                                      about_point=rig["neck"] + UP * (rig["bob"] + rig["rise"]))
                rig["head"] = head_t

        # table
        tu = _w(t, 2.10, 2.62)
        table.set_opacity(tu)
        table.move_to(table_c0 + DOWN * 1.15 * (1 - tu))

        # board pop + bump when the question lands
        bu = _w(t, 2.45, 2.90)
        if bu <= 0:
            board.set_opacity(0.0)
            board.move_to([-0.45, -0.66, 0])
        else:
            bump = 0.055 * math.sin((t - 3.52) / 0.46 * math.pi) if 3.52 < t < 3.98 else 0.0
            pop = max(0.03, min(1.10, _over(t, 2.45, 2.90)))
            want = board_w0 * pop * (1.0 + bump)
            if abs(want - st_board["w"]) > 1e-6:
                board.scale(want / max(1e-6, st_board["w"]))
                st_board["w"] = board.width
            board.set_opacity(_w(t, 2.45, 2.60))
            board.move_to([-0.45, -0.66, 0])

        # money on the board
        mu = _w(t, 3.72, 4.06)
        if mu <= 0:
            money_sm.set_opacity(0.0)
            money_sm.move_to([-1.22, -1.16, 0])
        else:
            pop = max(0.03, min(1.12, _over(t, 3.72, 4.06)))
            want = money_w0 * pop
            if abs(want - st_money["w"]) > 1e-6:
                money_sm.scale(want / max(1e-6, st_money["w"]))
                st_money["w"] = money_sm.width
            money_sm.set_opacity(_w(t, 3.72, 3.84))
            money_sm.move_to([-1.22, -1.16, 0])

        # dice drop
        for dgrp, dpos, da in ((die1, die1_pos, 3.05), (die2, die2_pos, 3.30)):
            h = _drop_off(t, da)
            if h is None:
                dgrp.set_opacity(0.0)
                h = 1.35
            else:
                dgrp.set_opacity(_w(t, da, da + 0.10))
            dgrp.move_to(dpos + UP * h)

        # clipboard slide-in + checklist ticks
        cu = _w(t, 3.78, 4.28)
        clip.set_opacity(cu)
        clip.move_to(clip_base + LEFT * 1.0 * (1 - cu) + UP * (0.03 * math.sin(t * 1.7)))
        for i, chk in enumerate(checks):
            ta = check_times[i]
            if t <= ta:
                chk.set_opacity(0.0)
            else:
                pu = max(0.03, min(1.18, _over(t, ta, ta + 0.26)))
                want = chk_w0[i] * pu
                if abs(want - st_chk[i]) > 1e-6:
                    chk.scale(want / max(1e-6, st_chk[i]))
                    st_chk[i] = chk.width
                chk.set_opacity(cu * _w(t, ta, ta + 0.08))

        # question bubble: pop, bob, fly into the board
        if t <= 0.70:
            qb.set_opacity(0.0)
            qtail1.set_opacity(0.0)
            qtail2.set_opacity(0.0)
            qb.move_to(qb_pos)
        else:
            fly = _w(t, 3.15, 3.62)
            tgt = np.array([-0.45, -0.66, 0.0])
            cur = qb_pos + (tgt - qb_pos) * fly + UP * (0.04 * math.sin(t * 2.6) * (1 - fly))
            pop = max(0.03, min(1.18, _over(t, 0.70, 1.12)))
            want = q_w0 * pop * (1.0 - 0.88 * fly)
            if abs(want - st_qb["w"]) > 1e-6:
                qb.scale(want / max(1e-6, st_qb["w"]))
                st_qb["w"] = qb.width
            qb.set_opacity(_w(t, 0.70, 0.84) * (1.0 - _w(t, 3.44, 3.66)))
            qb.move_to(cur)
            tf = _w(t, 0.70, 0.86) * (1.0 - _w(t, 3.15, 3.30))
            qtail1.set_opacity(tf)
            qtail2.set_opacity(tf)

        # lightbulb
        bul = _w(t, 3.62, 4.02)
        if bul <= 0:
            bulb_grp.set_opacity(0.0)
            bulb_grp.move_to(bulb_pos)
        else:
            pop = max(0.03, min(1.16, _over(t, 3.62, 4.02))) * (1.0 + 0.04 * math.sin(t * 4.2))
            want = bulb_w0 * pop
            if abs(want - st_bulb["w"]) > 1e-6:
                bulb_grp.scale(want / max(1e-6, st_bulb["w"]))
                st_bulb["w"] = bulb_grp.width
            bulb_grp.set_opacity(_w(t, 3.62, 3.78) * (1.0 - _w(t, 7.25, 7.65)))
            bulb_grp.move_to(bulb_pos + UP * (0.04 * math.sin(t * 2.8)))

        # sparkles burst around the board
        su2 = (t - 3.52) / 0.52
        sp_c = np.array([-0.45, -0.66, 0.0])
        for i, st in enumerate(sparks):
            if su2 <= 0 or su2 >= 1:
                st.set_opacity(0.0)
                continue
            ang = (i * 60 + 20) * DEGREES
            rad = 0.95 + 0.95 * ease(su2)
            st.move_to(sp_c + np.array([rad * math.cos(ang), rad * math.sin(ang), 0.0]))
            st.set_opacity(math.sin(su2 * math.pi))

    g.add_updater(scene_upd)
    return g


def make_research_scene(seconds, tracker, cfg):
    g = VGroup()

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    def _seg(t, a, b, va, vb):
        if t <= a:
            return va
        if t >= b:
            return vb
        return va + (vb - va) * ease((t - a) / (b - a))

    # ---------- background: cream wall + floor ----------
    g.add(Rectangle(width=14.6, height=8.3, fill_color="#EFE6D2", fill_opacity=1,
                    stroke_width=0).move_to([0, 0, 0]))
    for i in range(15):
        lx = -6.3 + i * 0.90
        g.add(Line([lx, -2.78, 0], [lx, 4.05, 0], color=DARK,
                   stroke_width=1, stroke_opacity=0.045))
    g.add(Rectangle(width=14.6, height=1.35, fill_color="#DECDAE", fill_opacity=1,
                    stroke_width=0).move_to([0, -3.46, 0]))
    g.add(Rectangle(width=14.6, height=0.12, fill_color="#D2C1A2", fill_opacity=1,
                    stroke_width=0).move_to([0, -2.80, 0]))

    # ---------- left: chance + initial condition icons ----------
    # Chance: a die
    die = make_die(5, 0.55).move_to([-5.35, 1.55, 0])
    die_lbl = Text("CHANCE", font_size=16, color=DARK, weight=BOLD).move_to([-5.35, 0.85, 0])
    g.add(die, die_lbl)

    # Initial condition: money stack
    money = make_money(5, 0.85).move_to([-5.35, -0.35, 0])
    money_lbl = Text("INITIAL CONDITION", font_size=15, color=DARK, weight=BOLD).move_to([-5.35, -1.15, 0])
    g.add(money, money_lbl)

    # ---------- center: success figure on a podium ----------
    podium = VGroup()
    podium.add(Rectangle(width=1.6, height=0.22, fill_color="#A9764A", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2.5).move_to([0, -1.05, 0]))
    podium.add(Rectangle(width=1.1, height=0.75, fill_color="#85582F", fill_opacity=1,
                         stroke_color=DARK, stroke_width=2.5).move_to([0, -1.55, 0]))
    podium.add(Text("SUCCESS", font_size=15, color=WHITE, weight=BOLD).move_to([0, -1.55, 0]))
    g.add(podium)

    person = make_observer("happy", "stand", scale=0.52)
    person.move_to([0, 0, 0])
    person.shift(UP * (-0.94 - person.get_bottom()[1]))
    g.add(person)

    trophy = make_trophy(0.7).move_to([0.95, 0.35, 0])
    g.add(trophy)

    # arrows from icons to person
    arr1 = Arrow(start=[-4.7, 1.55, 0], end=[-0.6, 0.3, 0], color=DARK,
                 stroke_width=3, buff=0.1, max_tip_length_to_length_ratio=0.12)
    arr2 = Arrow(start=[-4.7, -0.35, 0], end=[-0.6, -0.4, 0], color=DARK,
                 stroke_width=3, buff=0.1, max_tip_length_to_length_ratio=0.12)
    g.add(arr1, arr2)

    # ---------- right: bar chart ----------
    chart = VGroup()
    # axes
    x_axis = Line([1.9, -2.05, 0], [5.7, -2.05, 0], color=DARK, stroke_width=3)
    y_axis = Line([1.9, -2.05, 0], [1.9, 2.1, 0], color=DARK, stroke_width=3)
    chart.add(x_axis, y_axis)
    y_lbl = Text("Attributed to ability", font_size=13, color=DARK).rotate(90 * DEGREES).move_to([1.45, 0.0, 0])
    chart.add(y_lbl)

    bar_specs = [("Chance", 2.35, "#F05A4A"),
                 ("Initial", 2.60, "#EFC13B"),
                 ("Skill", 1.35, "#4FA9A6")]
    bar_xs = [2.6, 3.75, 4.9]
    bars = []
    bar_lbls = []
    for (name, h, col), bx in zip(bar_specs, bar_xs):
        bar = Rectangle(width=0.72, height=0.01, fill_color=col, fill_opacity=1,
                        stroke_color=DARK, stroke_width=2).move_to([bx, -2.05 + 0.005, 0])
        bars.append((bar, h, bx))
        lbl = Text(name, font_size=13, color=DARK, weight=BOLD).move_to([bx, -2.32, 0])
        bar_lbls.append(lbl)
        chart.add(bar, lbl)

    # dashed "actual skill" line
    skill_y = -2.05 + 1.35
    skill_line = DashedLine([1.9, skill_y, 0], [5.7, skill_y, 0], color="#2E8B57",
                            stroke_width=2.5, dash_length=0.12)
    skill_lbl = Text("actual skill", font_size=12, color="#2E8B57", weight=BOLD).move_to([5.0, skill_y + 0.22, 0])
    chart.add(skill_line, skill_lbl)

    # over-attribution annotation
    annot = Text("over-attribution", font_size=13, color=CORAL, weight=BOLD).move_to([3.15, 2.25, 0])
    annot_arrow = Arrow(start=[3.15, 2.05, 0], end=[3.15, 1.6, 0], color=CORAL,
                        stroke_width=2, buff=0, max_tip_length_to_length_ratio=0.2)
    chart.add(annot, annot_arrow)

    g.add(chart)

    # researcher with clipboard on far right
    res = make_observer("neutral", "stand", scale=0.42)
    res.move_to([6.0, -1.0, 0])
    res.shift(UP * (-1.0 - res.get_bottom()[1]))
    g.add(res)
    clip = VGroup()
    clip.add(RoundedRectangle(corner_radius=0.08, width=0.95, height=1.25,
                              fill_color="#B07A45", fill_opacity=1, stroke_color=DARK,
                              stroke_width=2.5))
    clip.add(Rectangle(width=0.78, height=0.95, fill_color="#FFFDF4", fill_opacity=1,
                       stroke_color=DARK, stroke_width=1.5).move_to([0, -0.03, 0]))
    clip.move_to([5.35, 0.15, 0])
    clip.rotate(-6 * DEGREES)
    g.add(clip)

    # initial opacities
    for mob in (die, die_lbl, money, money_lbl, podium, person,
                trophy, arr1, arr2, chart, res, clip):
        mob.set_opacity(0.0)

    st_bars = [0.01 for _ in bars]
    bar_base_y = -2.05

    def scene_upd(m):
        t = float(tracker.get_value())

        # chance + initial condition icons
        die.set_opacity(_w(t, 0.6, 1.1))
        die_lbl.set_opacity(_w(t, 0.7, 1.2))
        money.set_opacity(_w(t, 0.9, 1.4))
        money_lbl.set_opacity(_w(t, 1.0, 1.5))

        # arrows draw in
        arr1.set_opacity(_w(t, 1.6, 2.0))
        arr2.set_opacity(_w(t, 1.8, 2.2))

        # success figure + podium + trophy
        podium.set_opacity(_w(t, 2.0, 2.4))
        person.set_opacity(_w(t, 2.2, 2.7))
        trophy.set_opacity(_w(t, 2.5, 3.0))

        # chart
        chart.set_opacity(_w(t, 3.2, 3.8))

        # bars grow
        for i, (bar, h, bx) in enumerate(bars):
            if t < 3.6 + i * 0.35:
                bar.set_opacity(0.0)
                continue
            pu = _w(t, 3.6 + i * 0.35, 4.2 + i * 0.35)
            new_h = max(0.01, h * pu)
            # rebuild height by scaling
            if abs(new_h - st_bars[i]) > 1e-4 and st_bars[i] > 0:
                bar.stretch_to_fit_height(new_h)
                st_bars[i] = bar.height
            bar.move_to([bx, bar_base_y + new_h / 2.0, 0])
            bar.set_opacity(_w(t, 3.6 + i * 0.35, 3.75 + i * 0.35))

        # skill line + label appear
        skill_line.set_opacity(_w(t, 5.4, 5.9))
        skill_lbl.set_opacity(_w(t, 5.5, 6.0))

        # annotation appears later
        annot.set_opacity(_w(t, 6.0, 6.5) * (1.0 - _w(t, 11.5, 12.0)))
        annot_arrow.set_opacity(_w(t, 6.0, 6.5) * (1.0 - _w(t, 11.5, 12.0)))

        # researcher + clipboard
        res.set_opacity(_w(t, 7.0, 7.6))
        clip.set_opacity(_w(t, 7.2, 7.8))

        # gentle bob on person
        if t > 2.2:
            bob = 0.015 * math.sin(t * 2.0)
            person.move_to([0, -0.94 + bob, 0])

        # subtle emphasis: pulse bars a bit in the middle
        if 8.0 < t < 11.0:
            pulse = 1.0 + 0.03 * math.sin(t * 2.4)
            for bar, h, bx in bars:
                pass

    g.add_updater(scene_upd)
    return g


def make_experiment_scene(seconds, tracker, cfg):
    g = VGroup()

    def _w(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        return ease((t - a) / (b - a))

    def _over(t, a, b):
        u = _w(t, a, b)
        return 1.0 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2

    def _seg(t, a, b, va, vb):
        if t <= a:
            return va
        if t >= b:
            return vb
        return va + (vb - va) * ease((t - a) / (b - a))

    # ---------- background: cream wall + floor ----------
    g.add(Rectangle(width=14.6, height=8.3, fill_color="#EFE6D2", fill_opacity=1,
                    stroke_width=0).move_to([0, 0, 0]))
    for i in range(15):
        lx = -6.3 + i * 0.90
        g.add(Line([lx, -2.78, 0], [lx, 4.05, 0], color=DARK,
                   stroke_width=1, stroke_opacity=0.045))
    g.add(Rectangle(width=14.6, height=1.35, fill_color="#DECDAE", fill_opacity=1,
                    stroke_width=0).move_to([0, -3.46, 0]))
    g.add(Rectangle(width=14.6, height=0.12, fill_color="#D2C1A2", fill_opacity=1,
                    stroke_width=0).move_to([0, -2.80, 0]))

    # ---------- left: simple Monopoly game (mini board) ----------
    board = make_board(0.3)
    board.move_to([-5.3, 0.1, 0])
    board_lbl = Text("Simple Monopoly game", font_size=15, color=DARK, weight=BOLD).move_to([-5.3, -1.05, 0])

    # ---------- center: observer with surprised expression ----------
    person = make_observer("surprised", "point", scale=0.5)
    person.move_to([0, 0, 0])
    person.shift(UP * (-0.94 - person.get_bottom()[1]))
    ex = Text("!", font_size=42, color=CORAL).move_to([0, 1.35, 0])

    # ---------- right: bar chart, Monopoly vs Experiment ----------
    chart = VGroup()
    x_axis = Line([1.8, -2.05, 0], [5.7, -2.05, 0], color=DARK, stroke_width=3)
    y_axis = Line([1.8, -2.05, 0], [1.8, 1.5, 0], color=DARK, stroke_width=3)
    chart.add(x_axis, y_axis)
    y_lbl = Text("Result", font_size=13, color=DARK).rotate(90 * DEGREES).move_to([1.45, 0.0, 0])
    chart.add(y_lbl)

    bar_specs = [("Monopoly", 0.9, BLUE),
                 ("Experiment", 3.4, CORAL)]
    bar_xs = [2.6, 4.2]
    bars = []
    for (name, h, col), bx in zip(bar_specs, bar_xs):
        bar = Rectangle(width=0.72, height=0.01, fill_color=col, fill_opacity=1,
                        stroke_color=DARK, stroke_width=2).move_to([bx, -2.05 + 0.005, 0])
        bars.append((bar, h, bx))
        lbl = Text(name, font_size=13, color=DARK, weight=BOLD).move_to([bx, -2.32, 0])
        chart.add(bar, lbl)

    # arrow from the Monopoly bar top up to the Experiment bar top
    arr = Arrow(start=[2.6, -2.05 + 0.9, 0], end=[4.2, -2.05 + 3.4, 0],
                 color=CORAL, stroke_width=3, buff=0.1, max_tip_length_to_length_ratio=0.12)
    chart.add(arr)
    g.add(board, board_lbl, person, ex, chart)

    # initial opacities
    for mob in (board, board_lbl, person, ex, chart):
        mob.set_opacity(0.0)

    st_bars = [0.01 for _ in bars]
    bar_base_y = -2.05

    def scene_upd(m):
        t = float(tracker.get_value())

        # board + label
        board.set_opacity(_w(t, 0.5, 1.3))
        board_lbl.set_opacity(_w(t, 0.6, 1.5))
        # observer + exclamation
        person.set_opacity(_w(t, 0.9, 1.7))
        ex.set_opacity(_w(t, 1.0, 1.9))
        # chart
        chart.set_opacity(_w(t, 1.2, 2.0))
        # bars grow
        for i, (bar, h, bx) in enumerate(bars):
            start = 2.1 + i * 0.35
            if t < start:
                bar.set_opacity(0.0)
                continue
            pu = _w(t, start, start + 0.45)
            new_h = max(0.01, h * pu)
            if abs(new_h - st_bars[i]) > 1e-4 and st_bars[i] > 0:
                bar.stretch_to_fit_height(new_h)
                st_bars[i] = bar.height
            bar.move_to([bx, bar_base_y + new_h / 2.0, 0])
            bar.set_opacity(_w(t, start, start + 0.45))
        # arrow
        arr.set_opacity(_w(t, 2.9, 3.3))

    g.add_updater(scene_upd)
    return g


def build_beat(seconds, tracker, cfg):
    style = cfg["style"]
    font = style.get("font", "DejaVu Sans")
    caption_size = style.get("caption_size", 26)
    beat_id = seconds[0]["beat"]["id"]
    # Seconds 3-6: special heads-only fire faceoff scene.
    # Seconds 7-15: special no-character rules scene.
    _nums = [s.get("_file_num", -1) for s in seconds]
    if _nums and min(_nums) >= 3 and max(_nums) <= 6:
        return make_faceoff_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 7 and max(_nums) <= 15:
        return make_rules_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 16 and max(_nums) <= 21:
        return make_coinflip_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 22 and max(_nums) <= 37:
        return make_blackboard_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 38 and max(_nums) <= 49:
        return make_game_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 50 and max(_nums) <= 58:
        return make_rivalpath_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 59 and max(_nums) <= 66:
        return make_winnerpress_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 67 and max(_nums) <= 77:
        return make_chance_vs_skill_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 78 and max(_nums) <= 85:
        return make_selfmade_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 86 and max(_nums) <= 94:
        return make_berkeley_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 95 and max(_nums) <= 107:
        return make_research_scene(seconds, tracker, cfg)
    if _nums and min(_nums) >= 108 and max(_nums) <= 116:
        return make_experiment_scene(seconds, tracker, cfg)
    chars = _chars_from(seconds)
    st0 = seconds[0].get("state", {})

    g = VGroup()
    # No bottom caption text (user request).

    # characters
    obs_char = _get_char(chars, "observer")
    rival_char = _get_char(chars, "rival")
    obs_obj = None
    rival_obj = None
    obs_base = None
    rival_base = None

    # Fixed character identity: same size and position in every beat.
    # The JSON may only change the face feeling and the arm pose.
    OBS_SCALE, OBS_POS = 0.72, [-4.6, -0.85]
    RIVAL_SCALE, RIVAL_POS = 0.72, [4.6, -0.85]
    obs_expr = obs_char.get("expression", "neutral") if obs_char else "neutral"
    obs_pose = obs_char.get("pose", "stand") if obs_char else "stand"
    obs_obj = make_observer(obs_expr, obs_pose, scale=OBS_SCALE)
    obs_obj.move_to([OBS_POS[0], OBS_POS[1], 0])
    for _o in (obs_obj,):
        for _nm in ("_head_group","_arm_r_group","_arm_l_group","_eye_group"):
            _sg = getattr(_o, _nm, None)
            if _sg is not None:
                _sg._base_pts = []
                try:
                    _sg._base_center = _sg.get_center().copy()
                except Exception:
                    _sg._base_center = None
    obs_base = OBS_POS
    rival_expr = rival_char.get("expression", "neutral") if rival_char else "neutral"
    rival_obj = make_rival(rival_expr, scale=RIVAL_SCALE)
    rival_obj.move_to([RIVAL_POS[0], RIVAL_POS[1], 0])
    for _o in (rival_obj,):
        for _nm in ("_head_group","_arm_r_group","_arm_l_group","_eye_group"):
            _sg = getattr(_o, _nm, None)
            if _sg is not None:
                _sg._base_pts = []
                try:
                    _sg._base_center = _sg.get_center().copy()
                except Exception:
                    _sg._base_center = None
    rival_base = RIVAL_POS

    # common board
    board = None
    board_center = [0, -1.45, 0]
    board_state = sample_channel(seconds, "board")
    if beat_id not in ("F026", "F027"):
        board = make_board(st0.get("board", {}).get("scale", 0.82))
        board.move_to(board_center)
        g.add(board)
    # characters in front of the board
    if obs_obj is not None:
        g.add(obs_obj)
    if rival_obj is not None:
        g.add(rival_obj)

    # ---- beat-specific props ----
    trophy = None
    qmarks = None
    book = None
    tokens = None
    token_path_you = None
    token_path_rival = None
    money_you = None
    money_rival = None
    dice = None
    badge2x = None
    scale_obj = None
    hand = None
    coin = None
    trails = None
    twocoins = None
    persian = None
    crown = None
    go_arrow = None
    bars = None
    hmm = None
    plus_money = None
    bars_title = None

    if beat_id == "F004":
        trophy = make_trophy().move_to([0, 1.1, 0])
        g.add(trophy)
    if beat_id == "F005":
        t1 = make_token(CORAL).move_to([-1.6, -1.45, 0])
        t2 = make_token(BLUE).move_to([1.6, -1.45, 0])
        tokens = VGroup(t1, t2)
        g.add(tokens)
    if beat_id == "F006":
        q1 = Text("?", font_size=44, color=CORAL, weight=BOLD).move_to([-3.9, 1.3, 0])
        q2 = Text("?", font_size=44, color=BLUE, weight=BOLD).move_to([3.9, 1.3, 0])
        qmarks = VGroup(q1, q2)
        g.add(qmarks)
    if beat_id == "F007":
        book_l = Rectangle(width=1.3, height=1.0, fill_color="#FFF6E8",
                           fill_opacity=1, stroke_color=DARK, stroke_width=2).rotate(
            14 * DEGREES)
        book_l.move_to([-0.62, 0.35, 0])
        book_r = Rectangle(width=1.3, height=1.0, fill_color="#FFF6E8",
                           fill_opacity=1, stroke_color=DARK, stroke_width=2).rotate(
            -14 * DEGREES)
        book_r.move_to([0.62, 0.35, 0])
        book = VGroup(book_l, book_r)
        g.add(book)
    if beat_id == "F008":
        t1 = make_token(CORAL).move_to([-1.8, -1.45, 0])
        t2 = make_token(BLUE).move_to([1.8, -1.45, 0])
        tokens = VGroup(t1, t2)
        g.add(tokens)
    if beat_id == "F009":
        money_you = make_money(4).move_to([-3.1, -1.2, 0])
        money_rival = make_money(4).move_to([3.1, -1.2, 0])
        g.add(money_you, money_rival)
    if beat_id == "F010":
        die = make_die(5, 0.85).move_to([-1.0, 0.2, 0])
        skill = Circle(radius=0.45, fill_color=TEAL, fill_opacity=1,
                      stroke_color=DARK, stroke_width=2).move_to([1.0, 0.2, 0])
        skill_t = Text("SKILL", font_size=16, color="#FFF6E8", weight=BOLD).move_to(skill)
        luck_t = Text("LUCK", font_size=16, color=DARK).move_to([-1.0, -0.55, 0])
        dice = VGroup(die)
        g.add(die, skill, skill_t, luck_t)
    if beat_id == "F011":
        scale_obj = make_scale(0).move_to([0, 0.9, 0])
        g.add(scale_obj)
    if beat_id == "F012":
        hand = make_hand(0.9).move_to([-3.35, -0.05, 0])
        coin = make_coin(0.28, "heads").move_to([-3.35, 0.45, 0])
        g.add(hand, coin)
    if beat_id == "F013":
        coin = make_coin(0.75, "heads").move_to([0, 0.55, 0])
        g.add(coin)
    if beat_id == "F014":
        trails = VGroup(
            Arc(radius=0.55, start_angle=-100 * DEGREES, angle=80 * DEGREES,
                color=TEAL, stroke_width=2, stroke_opacity=0.6).move_to([0, 1.5, 0]),
            Arc(radius=0.42, start_angle=-100 * DEGREES, angle=80 * DEGREES,
                color=TEAL, stroke_width=2, stroke_opacity=0.4).move_to([0, 1.5, 0]),
        )
        coin = make_coin(0.38, "heads").move_to([0, 1.55, 0])
        g.add(trails, coin)
    if beat_id == "F015":
        coin = make_coin(0.18, "heads").move_to([0, 3.35, 0])
        g.add(coin)
    if beat_id == "F016":
        c1 = make_coin(0.5, "heads").move_to([-1.3, 0.5, 0])
        c2 = make_coin(0.5, "tails").move_to([1.3, 0.5, 0])
        twocoins = VGroup(c1, c2, Text("HEADS", font_size=16, color=DARK).next_to(c1, DOWN, buff=0.15),
                          Text("TAILS", font_size=16, color=DARK).next_to(c2, DOWN, buff=0.15))
        g.add(twocoins)
    if beat_id == "F017":
        coin = make_coin(0.6, "heads").move_to([0, 1.0, 0])
        persian = VGroup(
            Text("\u0634\u06cc\u0631 \u06cc\u0627 \u062e\u0637\u061f", font_size=44,
                 color=DARK).move_to([0, 2.55, 0]),
            Text("HEADS OR TAILS?", font_size=20, color=DARK).move_to([0, 2.1, 0]),
        )
        g.add(coin, persian)
    if beat_id == "F018":
        crown = make_crown().move_to([-4.6, 0.85, 0])
        coin = make_coin(0.3, "heads").move_to([0, -1.45, 0])
        g.add(crown, coin)
    if beat_id == "F019":
        scale_obj = make_scale(0).move_to([0, 0.9, 0])
        g.add(scale_obj)
    if beat_id == "F020":
        money_you = make_money(2).move_to([-3.2, -1.1, 0])
        money_rival = make_money(4).move_to([3.2, -1.3, 0])
        g.add(money_you, money_rival)
    if beat_id == "F021":
        money_you = make_money(8).move_to([-3.2, -1.2, 0])
        money_rival = make_money(4).move_to([3.2, -1.4, 0])
        badge2x = make_2x().move_to([-3.2, 0.55, 0])
        g.add(money_you, money_rival, badge2x)
    if beat_id == "F022":
        d1 = make_die(4, 0.55).move_to([-4.0, 0.55, 0])
        d2 = make_die(6, 0.55).move_to([-3.3, 0.9, 0])
        d3 = make_die(3, 0.55).move_to([3.9, 0.55, 0])
        dice = VGroup(d1, d2, d3)
        g.add(dice)
    if beat_id == "F023":
        d1 = make_die(5, 0.6).move_to([-1.7, -1.35, 0])
        d2 = make_die(2, 0.6).move_to([-0.9, -1.35, 0])
        d3 = make_die(4, 0.6).move_to([1.6, -1.35, 0])
        dice = VGroup(d1, d2, d3)
        g.add(dice)
    if beat_id == "F024":
        t1 = make_token(CORAL).move_to([2.3, -2.6, 0])
        go_arrow = make_go_arrow()
        tokens = VGroup(t1)
        g.add(tokens, go_arrow)
    if beat_id == "F025":
        money_you = make_money(7).move_to([-3.2, -1.2, 0])
        money_rival = make_money(3).move_to([3.4, -1.4, 0])
        plus_money = VGroup(
            Text("+$200", font_size=40, color=GREEN, weight=BOLD).move_to([-3.2, 0.7, 0]),
            Text("+$100", font_size=30, color=BLUE).move_to([3.4, 0.7, 0]),
        )
        g.add(money_you, money_rival, plus_money)
    if beat_id == "F026":
        bars = make_bars(2.9, 1.5)
        bars_title = Text("WEALTH GAP", font_size=40, color=DARK, weight=BOLD).move_to([0, 1.6, 0])
        g.add(bars, bars_title)
    if beat_id == "F027":
        bars = make_bars(3.3, 0.9)
        bars_title = Text("TIME...", font_size=32, color=DARK).move_to([0, 1.9, 0])
        money_you = make_money(6, 0.8).move_to([1.6, -0.9, 0])
        g.add(bars, bars_title, money_you)
    if beat_id == "F028":
        # Use the normal fixed characters. This beat only adds money props.
        money_you = make_money(10, 1.2).move_to([-2.6, -1.3, 0])
        money_rival = make_money(2, 0.7).move_to([2.8, -2.0, 0])
        g.add(money_you, money_rival)
    if beat_id == "F029":
        # Keep both characters in their normal size and place.
        # This beat only adds the HMM text.
        hmm = Text("HMM...", font_size=40, color=DARK, weight=BOLD).move_to([3.6, 1.5, 0])
        g.add(hmm)
    extras = make_extras(beat_id)
    g.add(extras)

    # ---- state-driven updaters ----
    coin_ch = sample_channel(seconds, "coin")
    hand_ch = sample_channel(seconds, "hand")
    crown_ch = sample_channel(seconds, "crown")
    trophy_ch = sample_channel(seconds, "trophy")
    twocoins_ch = sample_channel(seconds, "twocoins")
    qmarks_ch = sample_channel(seconds, "qmarks")
    book_ch = sample_channel(seconds, "book")
    tokens_ch = sample_channel(seconds, "tokens")
    money_ch = sample_channel(seconds, "money")
    dice_ch = sample_channel(seconds, "dice")
    badge_ch = sample_channel(seconds, "badge2x")
    scale_ch = sample_channel(seconds, "scale")
    bars_ch = sample_channel(seconds, "bars")
    go_arrow_ch = sample_channel(seconds, "go_arrow")
    board_ch = sample_channel(seconds, "board")
    cam_zoom_ch = sample_channel(seconds, "cam_zoom")
    rival_alpha_ch = sample_channel(seconds, "rival_alpha")
    hmm_ch = sample_channel(seconds, "hmm_bob")

    # coin updater
    if coin is not None:
        coin_base_w = coin.width
        coin._ang = [0.0]
        def coin_upd(m):
            st = coin_ch(tracker.get_value())
            if not st:
                return
            x = st.get("x", 0.0)
            y = st.get("y", 0.55)
            ang = st.get("angle", 0.0)
            sc = st.get("scale", 0.6)
            al = st.get("alpha", 1.0)
            coin.move_to([x, y, 0])
            coin.scale_to_fit_width(max(0.05, coin_base_w * sc))
            squash = 0.7 + 0.3 * abs(math.cos(ang * 2 * math.pi))
            coin.stretch_to_fit_width(max(0.05, coin_base_w * sc * squash))
            delta = (ang - coin._ang[0]) * 360.0
            coin.rotate(delta * DEGREES, about_point=coin.get_center())
            coin.set_opacity(al)
            coin._ang[0] = ang
        coin.add_updater(coin_upd)

    if hand is not None:
        def hand_upd(m):
            st = hand_ch(tracker.get_value())
            if not st:
                return
            y = st.get("y", -0.05)
            al = st.get("alpha", 1.0)
            hand.move_to([-3.35, y, 0])
            hand.set_opacity(al)
        hand.add_updater(hand_upd)

    if crown is not None:
        def crown_upd(m):
            st = crown_ch(tracker.get_value())
            if not st:
                return
            crown.set_opacity(st.get("alpha", 0.0))
        crown.add_updater(crown_upd)

    if trophy is not None:
        def trophy_upd(m):
            st = trophy_ch(tracker.get_value())
            if not st:
                return
            trophy.move_to([0, st.get("y", 1.0), 0])
            trophy.set_opacity(st.get("alpha", 1.0))
        trophy.add_updater(trophy_upd)

    if twocoins is not None:
        def tc_upd(m):
            st = twocoins_ch(tracker.get_value())
            if not st:
                return
            twocoins.set_opacity(st.get("alpha", 1.0))
        twocoins.add_updater(tc_upd)

    if qmarks is not None:
        def qm_upd(m):
            st = qmarks_ch(tracker.get_value())
            if not st:
                return
            bob = st.get("bob", 0.0)
            qmarks.shift(UP * (bob - getattr(qmarks, "_last_bob", 0)))
            qmarks._last_bob = bob
        qmarks.add_updater(qm_upd)

    if book is not None:
        # store base rotations
        book._open = [0.0]
        def book_upd(m):
            st = book_ch(tracker.get_value())
            if not st:
                return
            ang = st.get("open", 14.0)
            delta = ang - book._open[0]
            book[0].rotate(delta * DEGREES, about_point=[-0.02, 0.4, 0])
            book[1].rotate(-delta * DEGREES, about_point=[0.02, 0.4, 0])
            book._open[0] = ang
        book.add_updater(book_upd)

    if tokens is not None and tokens_ch is not None:
        # token positions
        if beat_id == "F024":
            path = RoundedRectangle(width=3.2, height=1.9, corner_radius=0.15,
                                   stroke_width=0, fill_opacity=0).move_to(board_center)
            def tok_upd(m):
                st = tokens_ch(tracker.get_value())
                if not st:
                    return
                t = st.get("you_t", 0.5)
                pt = path.point_from_proportion(t % 1.0)
                tokens[0].move_to(pt)
                tokens[0].set_opacity(1.0)
            tokens.add_updater(tok_upd)
        else:
            def tok_upd2(m):
                st = tokens_ch(tracker.get_value())
                if not st:
                    return
                t = st.get("you_t", 0.5)
                x = -1.6 + 3.2 * t
                tokens[0].move_to([x, -1.45, 0])
                tokens[1].move_to([-x, -1.45, 0])
            tokens.add_updater(tok_upd2)

    if money_you is not None or money_rival is not None:
        money_ch_f = money_ch
        def money_upd(m):
            st = money_ch_f(tracker.get_value())
            if not st:
                return
            you = st.get("you", 4)
            riv = st.get("rival", 4)
            if money_you is not None:
                for i, bill in enumerate(money_you):
                    if i % 2 == 0:
                        bill.set_opacity(1.0 if (you - (i // 2)) > 0.0 else 0.0)
            if money_rival is not None:
                for i, bill in enumerate(money_rival):
                    if i % 2 == 0:
                        bill.set_opacity(1.0 if (riv - (i // 2)) > 0.0 else 0.0)
        if money_you is not None:
            money_you.add_updater(money_upd)
        if money_rival is not None:
            money_rival.add_updater(money_upd)

    if dice is not None:
        dice_ch_f = dice_ch
        dice._spin = [0.0]
        def dice_upd(m):
            st = dice_ch_f(tracker.get_value())
            if not st:
                return
            ang = st.get("spin", 0.0)
            delta = ang - dice._spin[0]
            for d in dice:
                d.rotate(delta * 2 * math.pi, about_point=d.get_center())
            dice._spin[0] = ang
        dice.add_updater(dice_upd)

    if badge2x is not None:
        def badge_upd(m):
            st = badge_ch(tracker.get_value())
            if not st:
                return
            badge2x.set_opacity(st.get("alpha", 1.0))
        badge2x.add_updater(badge_upd)

    if scale_obj is not None:
        # find beam, pans in scale_obj
        beam = scale_obj[2]
        pan_l = scale_obj[3]
        pan_r = scale_obj[4]
        scale_obj._tilt = [0.0]
        def scale_upd(m):
            st = scale_ch(tracker.get_value())
            if not st:
                return
            tilt = st.get("tilt", 0.0)
            delta = tilt - scale_obj._tilt[0]
            beam.rotate(delta * DEGREES, about_point=beam.get_center())
            pan_l.move_to(beam.get_start() + DOWN * 0.32)
            pan_r.move_to(beam.get_end() + DOWN * 0.32)
            scale_obj._tilt[0] = tilt
        scale_obj.add_updater(scale_upd)

    if bars is not None:
        bar1 = bars[0]
        bar2 = bars[1]
        v1 = bars[5]
        v2 = bars[6]
        bars_ch_f = bars_ch
        def bars_upd(m):
            st = bars_ch_f(tracker.get_value())
            if not st:
                return
            a = max(0.05, st.get("you", 2.9))
            b = max(0.05, st.get("rival", 1.5))
            base_y = -2.55
            bar1.stretch_to_fit_height(a)
            bar1.move_to([-0.7, base_y + a / 2, 0])
            bar2.stretch_to_fit_height(b)
            bar2.move_to([0.7, base_y + b / 2, 0])
            v1.become(Text(f"{a:.1f}", font_size=18, color=DARK))
            v2.become(Text(f"{b:.1f}", font_size=18, color=DARK))
            v1.next_to(bar1, UP, buff=0.07)
            v2.next_to(bar2, UP, buff=0.07)
        bars.add_updater(bars_upd)

    if go_arrow is not None:
        def ga_upd(m):
            st = go_arrow_ch(tracker.get_value())
            if not st:
                return
            go_arrow.set_opacity(st.get("alpha", 1.0))
        go_arrow.add_updater(ga_upd)


    if board is not None:
        board_ch_f = board_ch
        board._sc = [board.scale_factor if hasattr(board, "scale_factor") else 1.0]
        # use state scale
        def board_upd(m):
            st = board_ch_f(tracker.get_value())
            if not st:
                return
            sc = st.get("scale", 0.82)
            # absolute scale via width
            base_w = 4.4 * 0.82
            board.scale_to_fit_width(base_w * (sc / 0.82))
            board.move_to(board_center)
        board.add_updater(board_upd)

    if hmm is not None:
        hmm_ch_f = hmm_ch
        def hmm_upd(m):
            st = hmm_ch_f(tracker.get_value())
            if st is None:
                return
            val = st if not isinstance(st, dict) else st.get("hmm_bob", 0.0)
            hmm.shift(UP * (val - getattr(hmm, "_last", 0)))
            hmm._last = val
        hmm.add_updater(hmm_upd)

    # The rival stays fully visible in every beat (no fade).

    extra_ch = sample_channel(seconds, "extra")
    if extras is not None and len(extras) > 0:
        extras._pul = [0.0]
        def extras_upd(m):
            st = extra_ch(tracker.get_value())
            if not isinstance(st, dict):
                return
            base = 0.35
            for k, v in st.items():
                if isinstance(v, (int, float)):
                    base = max(base, float(v))
            pul = 1.0 + 0.08 * math.sin(tracker.get_value() * 2 * math.pi)
            extras.set_opacity(base * pul)
            # drift for money/confetti beats
            if beat_id in ("F004", "F018", "F020", "F025"):
                extras.shift(UP * (0.002 * math.sin(tracker.get_value() * 4)))
        extras.add_updater(extras_upd)

    # ---- FULL character animation (per-beat state: char_motion) ----
    char_ch = sample_channel(seconds, "char_motion")
    def _restore(sg):
        # rebuild subgroup points from stored base, then re-apply handled by caller rotations
        pts = getattr(sg, "_base_pts", None)
        if pts:
            try:
                sg.set_points_as_corners(pts)
            except Exception:
                pass
    def _rotate_about(sg, angle_deg, pivot_offset):
        # pivot_offset: [x,y] in char-local coords (already scaled), char origin at build 0,0 then moved.
        # We rotate around pivot = char_center + pivot_offset_world where char_center = base char pos + (0, bob)
        pass
    def make_char_updater(char_obj, base, phase, beat_id_local, is_observer):
        st = {"head": 0.0, "arm_r": 0.0, "arm_l": 0.0, "look": (0.0, 0.0), "blink": 1.0, "slide": 0.0, "bob": 0.0}
        def upd(m):
            if char_ch is None:
                return
            cm = char_ch(tracker.get_value())
            if not isinstance(cm, dict):
                return
            val = tracker.get_value()
            bob = 0.018 * math.sin(val * 2 * math.pi + phase)
            expr = (cm.get("observer_expr") if is_observer else cm.get("rival_expr")) or ""
            bounce = 0.045 * abs(math.sin(val * 2 * math.pi + phase)) if expr == "happy" else 0.0
            slide_x = 0.0
            if beat_id_local == "F002" and not is_observer:
                slide_x = 2.2 * (1.0 - ease(min(1.0, val / 3.0)))
            dy = bob + bounce
            char_obj.move_to([base[0] + slide_x, base[1] + dy, 0])
            # NOTE move_to already moved subgroups; rotations below are deltas about current pivots.
            hg = getattr(char_obj, "_head_group", None)
            if hg is not None:
                tilt = float(cm.get("obs_head" if is_observer else "riv_head", 0.0) or 0.0)
                d = tilt - st["head"]
                if abs(d) > 1e-9:
                    piv = np.array([base[0] + slide_x, base[1] + dy + 0.98 * 0.72, 0])
                    hg.rotate(d * DEGREES, about_point=piv)
                    st["head"] = tilt
            for side, key in (("r", "obs_arm_r" if is_observer else "riv_arm_r"), ("l", "obs_arm_l" if is_observer else "riv_arm_l")):
                ag = getattr(char_obj, f"_arm_{side}_group", None)
                if ag is None:
                    continue
                ang = float(cm.get(key, 0.0) or 0.0)
                d = ang - st[f"arm_{side}"]
                if abs(d) > 1e-9:
                    sx = 0.50 * 0.72 if side == "r" else -0.50 * 0.72
                    piv = np.array([base[0] + slide_x + sx, base[1] + dy + 0.78 * 0.72, 0])
                    ag.rotate(d * DEGREES, about_point=piv)
                    st[f"arm_{side}"] = ang
            eg = getattr(char_obj, "_eye_group", None)
            if eg is not None:
                look = cm.get("obs_look" if is_observer else "riv_look", [0.0, 0.0]) or [0.0, 0.0]
                lk = (float(look[0]), float(look[1])) if isinstance(look, (list, tuple)) and len(look) >= 2 else (0.0, 0.0)
                dx = lk[0] - st["look"][0]; dyy = lk[1] - st["look"][1]
                if dx or dyy:
                    eg.shift(RIGHT * dx + UP * dyy)
                    st["look"] = lk
                ph = (val + phase) % 3.0
                blink = 0.15 if ph < 0.12 else 1.0
                if blink != st["blink"]:
                    ratio = blink / st["blink"] if st["blink"] else 1.0
                    try:
                        eg.scale(ratio, about_point=eg.get_center(), axis=1)
                    except Exception:
                        pass
                    st["blink"] = blink
        return upd
    if obs_obj is not None and obs_base is not None:
        obs_obj.add_updater(make_char_updater(obs_obj, obs_base, 0.0, beat_id, True))
    if rival_obj is not None and rival_base is not None:
        rival_obj.add_updater(make_char_updater(rival_obj, rival_base, 1.7, beat_id, False))

    # Keep both characters in front of board and props in every beat.
    if obs_obj is not None:
        g.remove(obs_obj)
        g.add(obs_obj)
    if rival_obj is not None:
        g.remove(rival_obj)
        g.add(rival_obj)

    return g


def render_all(cfg, quality_name=None, limit=None, output=None, audio=None):
    if quality_name is None:
        quality_name = cfg["quality"]["name"]
    preset = cfg["presets"][quality_name]
    width = preset["width"]
    height = preset["height"]
    fps = preset["fps"]

    ROOT = _HERE.parent

    def _rp(p):
        p = Path(p)
        if p.is_absolute():
            return p
        if p.exists():
            return p.resolve()
        return (ROOT / p).resolve()

    audio_file = audio or cfg["audio"]
    audio_path = _rp(audio_file)
    if not audio_path.exists():
        print(f"Error: audio file '{audio_file}' not found.")
        return False
    seconds_dir = str(_rp(cfg["seconds_dir"]))
    seconds = load_seconds(seconds_dir)
    if not seconds:
        print("Error: no second JSON files found.")
        return False
    total_seconds = len(seconds)
    audio_duration = get_audio_duration(audio_path)
    if not audio_duration:
        print("Error: could not read audio duration.")
        return False

    frames_list = frames_for_audio(audio_duration, fps, total_seconds)
    if limit:
        seconds = seconds[:limit]

    groups = group_beats(seconds)

    output_video = str(_rp(output)) if output else str(_rp(cfg["output"]))
    media_dir = str(_rp(cfg["media_dir"]))

    config.pixel_width = width
    config.pixel_height = height
    config.frame_rate = fps
    config.media_dir = media_dir
    config.output_file = "monopoly_part1_paper"
    config.disable_caching = True
    config.progress_bar = "none"
    # Render the foreground with transparency; the painted blue wooden board,
    # drop shadow and paper texture are added in the compositing step.
    config.transparent = True
    config.background_opacity = 0.0
    config.background_color = cfg["style"]["background"]

    class FilmScene(MovingCameraScene):
        def construct(self):
            self.camera.background_color = cfg["style"]["background"]
            bg = build_background(cfg)
            self.add(bg)
            # global camera updater placeholder
            for grp in groups:
                beat_seconds = grp["seconds"]
                # frames for this beat
                first_num = beat_seconds[0]["_file_num"]
                beat_frames = [frames_list[s["_file_num"]] for s in beat_seconds]
                tracker = ValueTracker(0)
                stage = build_beat(beat_seconds, tracker, cfg)
                stage.set_z_index(2)

                # camera zoom updater
                zoom_ch = sample_channel(beat_seconds, "cam_zoom")

                def cam_upd(m):
                    # Fixed camera size in every beat.
                    self.camera.frame.scale_to_fit_width(cfg_frame_width)

                self.camera.frame.add_updater(cam_upd)

                # fade in
                transition = beat_seconds[0].get("transition", {})
                fade = transition.get("in_duration", 0.42) if transition.get("in") == "fade" else 0.0
                if fade > 0:
                    self.play(FadeIn(stage, run_time=fade))
                else:
                    self.add(stage)

                # animate tracker per second
                for k in range(len(beat_seconds)):
                    target = float(k)
                    # first second: account for fade
                    if k == 0 and fade > 0:
                        run_time = max(0.01, beat_frames[0] / fps - fade)
                        self.play(tracker.animate.set_value(target + 1.0), run_time=run_time,
                                  rate_func=linear)
                    else:
                        run_time = max(0.01, beat_frames[k] / fps)
                        self.play(tracker.animate.set_value(target + 1.0), run_time=run_time,
                                  rate_func=linear)

                self.camera.frame.remove_updater(cam_upd)
                self.remove(stage)

    cfg_frame_width = width / height * 8.0  # manim frame width at 16:9 ~14.22
    # correct frame width for 16:9 is 14.222 regardless of pixels; use config
    cfg_frame_width = 14.2222

    # give every filled shape a real paper / felt / fabric material,
    # tone-on-tone cut edges and hand-cut wobbly outlines (Cairo camera patch)
    import paper_render
    paper_render.install()

    try:
        scene = FilmScene()
        scene.render()
    except Exception as e:
        print(f"Render failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    # find silent video
    video_path = None
    fw = getattr(getattr(scene, "renderer", None), "file_writer", None)
    if fw is not None and getattr(fw, "movie_file_path", None):
        video_path = Path(fw.movie_file_path)
    if video_path is None or not video_path.exists():
        candidates = sorted(Path(media_dir).rglob("*.mp4"),
                            key=lambda p: p.stat().st_mtime, reverse=True)
        if candidates:
            video_path = candidates[0]
    if video_path is None or not video_path.exists():
        print("Error: Manim video file not found.")
        return False
    print(f"Silent video: {video_path}")

    out_path = Path(output_video)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    audio_bitrate = cfg["ffmpeg"].get("audio_bitrate", "320k")
    ff = cfg.get("ffmpeg", {})
    import compose_paper
    ok = compose_paper.compose(
        video_path, audio_path, out_path,
        width=width, height=height, fps=fps,
        crf=ff.get("crf", "15"), audio_bitrate=audio_bitrate,
    )
    if not ok:
        print("ffmpeg composite failed:")
        return False
    print(f"Done: {out_path}")
    return True


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--quality", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--audio", default=None)
    args = parser.parse_args()

    cfg = load_config(args.config)
    ok = render_all(cfg, quality_name=args.quality, limit=args.limit,
                    output=args.output, audio=args.audio)
    if not ok:
        raise SystemExit(1)


class SecondRenderer:
    def __init__(self, seconds_dir=None, audio_file=None):
        cfg = load_config()
        self.seconds_dir = Path(seconds_dir or cfg["seconds_dir"])
        self.audio_file = audio_file or cfg["audio"]
        self.beats = load_seconds(str(self.seconds_dir))


if __name__ == "__main__":
    main()
