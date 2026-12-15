"""
describe_seconds.py - write the detailed per-second JSON descriptions.

Run:  python3 describe_seconds.py
It rewrites scenes/seconds/second_000.json ... second_116.json and
scene_manifest.json from the 30-beat plan.

Every second file now carries:
  shot / composition / background / characters / props / state / camera /
  lighting / overlays / transition / narration / render notes.

The renderer (animator.py) reads the numeric `state` block of each second.
Values change per second inside a beat, so props move smoothly.
"""

import json
import math
from pathlib import Path

SECONDS_DIR = Path("scenes/seconds")
AUDIO_TOTAL = 116.28

# Seconds per beat (from the original 117-file layout).
BEAT_LENGTHS = [
    ("F001", 4), ("F002", 4), ("F003", 4), ("F004", 4), ("F005", 4),
    ("F006", 4), ("F007", 4), ("F008", 4), ("F009", 3), ("F010", 4),
    ("F011", 4), ("F012", 4), ("F013", 4), ("F014", 4), ("F015", 4),
    ("F016", 4), ("F017", 3), ("F018", 4), ("F019", 4), ("F020", 4),
    ("F021", 4), ("F022", 4), ("F023", 4), ("F024", 4), ("F025", 3),
    ("F026", 4), ("F027", 4), ("F028", 4), ("F029", 4), ("F030", 4),
]

TITLES = {
    "F001": "The Hook", "F002": "The Invitation", "F003": "Two Competitors",
    "F004": "The Objective", "F005": "The Race", "F006": "Complete Strangers",
    "F007": "Same Rules", "F008": "Identical Board", "F009": "Equal Opportunities",
    "F010": "Luck and Skill", "F011": "The Fair Competition",
    "F012": "Something Is About to Happen", "F013": "The Coin", "F014": "The Toss",
    "F015": "Suspended in Midair", "F016": "Heads or Tails?", "F017": "The Question",
    "F018": "The Winning Result", "F019": "The Rules Change",
    "F020": "Double Starting Money", "F021": "Money Comparison",
    "F022": "One Die vs Two Dice", "F023": "Rolling Advantage",
    "F024": "Crossing GO", "F025": "Double Income",
    "F026": "The Wealth Gap Begins", "F027": "The Advantage Accumulates",
    "F028": "The Game Is No Longer Equal", "F029": "The Observer's Reaction",
    "F030": "Transition to the Next Section",
}

NARRATION = {
    "F001": "The main character appears. A Monopoly board unfolds in front of him.",
    "F002": "He gestures toward the board as a second player appears.",
    "F003": "Wide shot: both players sit opposite each other at the table.",
    "F004": "A trophy or victory symbol appears above the Monopoly board.",
    "F005": "Both players move their game tokens toward the objective.",
    "F006": "Show that the two players are complete strangers. Use facial expressions and awkward eye contact.",
    "F007": "Show the rulebook opening. Both players receive identical rule symbols.",
    "F008": "Top-down view of the board, showing the two players in symmetrical positions.",
    "F009": "Show equal starting conditions: identical initial money piles and equal opportunities.",
    "F010": "Show dice as a symbol of luck and a strategy/thinking symbol as a representation of skill.",
    "F011": "Show a balanced scale representing apparently fair competition.",
    "F012": "Change the atmosphere slightly. A hand holding a coin enters the scene.",
    "F013": "Close-up of the coin between the fingers.",
    "F014": "The coin is tossed into the air with clear rotation and motion trails.",
    "F015": "Both players look upward, following the spinning coin.",
    "F016": "Show two possible outcomes of the coin toss without revealing the result yet.",
    "F017": "Freeze the coin dramatically in the air. Display the Persian text: \u00ab\u0634\u06cc\u0631 \u06cc\u0627 \u062e\u0637?\u00bb",
    "F018": "The coin lands. The main character wins the toss.",
    "F019": "The balanced scale suddenly tilts. The visual atmosphere communicates that the rules are no longer equal.",
    "F020": "The main character receives a pile of money twice as large as the opponent's.",
    "F021": "Show a clear visual comparison of the two starting amounts, with a prominent 2X indicator.",
    "F022": "The opponent receives one die, while the main character receives two dice.",
    "F023": "Both players roll: the main character rolls two dice, the opponent rolls one.",
    "F024": "The main character's token passes the GO starting square.",
    "F025": "The main character receives twice as much money for passing GO, while the opponent receives the smaller amount.",
    "F026": "The difference between the players' wealth becomes visible.",
    "F027": "Show a short time-lapse of the main character accumulating money and properties while the opponent falls behind.",
    "F028": "Wide shot: the initially symmetrical table is now visibly unequal.",
    "F029": "Close-up of the main character adjusting his glasses with a curious or slightly surprised expression.",
    "F030": "End with a visually engaging transition toward the next part of the documentary.",
}

SHOTS = {
    "F001": ("establishing", "wide", "eye_level", "board"),
    "F002": ("interaction", "medium_wide", "eye_level", "observer"),
    "F003": ("two_shot", "wide", "eye_level", "center"),
    "F004": ("symbol", "wide", "low_angle", "trophy"),
    "F005": ("two_shot", "medium", "slightly_high", "tokens"),
    "F006": ("two_shot", "medium", "eye_level", "faces"),
    "F007": ("insert", "medium", "high_angle", "rulebook"),
    "F008": ("overhead", "wide", "top_down", "board"),
    "F009": ("two_shot", "wide", "eye_level", "money"),
    "F010": ("symbol", "medium", "eye_level", "dice"),
    "F011": ("symbol", "medium", "eye_level", "scale"),
    "F012": ("insert", "medium", "eye_level", "hand"),
    "F013": ("close_up", "close", "eye_level", "coin"),
    "F014": ("action", "medium_wide", "low_angle", "coin"),
    "F015": ("reaction", "medium", "low_angle", "coin"),
    "F016": ("symbol", "medium", "eye_level", "two_coins"),
    "F017": ("freeze", "close", "eye_level", "coin"),
    "F018": ("result", "medium", "eye_level", "observer"),
    "F019": ("symbol", "medium", "eye_level", "scale"),
    "F020": ("reveal", "medium", "eye_level", "money"),
    "F021": ("comparison", "wide", "eye_level", "money"),
    "F022": ("insert", "medium", "high_angle", "dice"),
    "F023": ("action", "medium", "high_angle", "dice"),
    "F024": ("action", "medium", "top_down", "token"),
    "F025": ("result", "wide", "eye_level", "money"),
    "F026": ("chart", "medium", "eye_level", "bars"),
    "F027": ("chart", "medium", "eye_level", "bars"),
    "F028": ("wide", "wide", "eye_level", "table"),
    "F029": ("close_up", "close", "eye_level", "face"),
    "F030": ("transition", "wide", "eye_level", "right_edge"),
}

# Characters per beat: (observer, rival)
# Both characters appear in every beat at the same size and position.
CAST = {
    "F001": (True, True), "F002": (True, True), "F003": (True, True),
    "F004": (True, True), "F005": (True, True), "F006": (True, True),
    "F007": (True, True), "F008": (True, True), "F009": (True, True),
    "F010": (True, True), "F011": (True, True), "F012": (True, True),
    "F013": (True, True), "F014": (True, True), "F015": (True, True),
    "F016": (True, True), "F017": (True, True), "F018": (True, True),
    "F019": (True, True), "F020": (True, True), "F021": (True, True),
    "F022": (True, True), "F023": (True, True), "F024": (True, True),
    "F025": (True, True), "F026": (True, True), "F027": (True, True),
    "F028": (True, True), "F029": (True, True), "F030": (True, True),
}

EXPRESSIONS = {
    "F001": ("neutral", "neutral"), "F002": ("neutral", "neutral"),
    "F003": ("neutral", "neutral"), "F004": ("happy", "neutral"),
    "F005": ("neutral", "neutral"), "F006": ("curious", "surprised"),
    "F007": ("neutral", "neutral"), "F009": ("neutral", "neutral"),
    "F010": ("curious", "neutral"), "F011": ("neutral", "neutral"),
    "F012": ("curious", "neutral"), "F013": ("surprised", "surprised"),
    "F014": ("surprised", "surprised"), "F015": ("surprised", "surprised"),
    "F016": ("curious", "curious"), "F017": ("curious", "curious"),
    "F018": ("happy", "surprised"), "F019": ("surprised", "neutral"),
    "F020": ("happy", "neutral"), "F021": ("happy", "neutral"),
    "F022": ("curious", "neutral"), "F023": ("happy", "neutral"),
    "F024": ("happy", "neutral"), "F025": ("happy", "neutral"),
    "F028": ("happy", "neutral"), "F029": ("curious", "neutral"),
    "F030": ("neutral", "neutral"),
}

POSES = {
    "F002": ("point", "stand"), "F012": ("hold_up", "stand"),
    "F018": ("stand", "stand"), "F020": ("stand", "stand"),
    "F029": ("adjust", "stand"),
}


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    return t * t * (3 - 2 * t)


def character(kind, expression, pose, scale=0.72, x=None):
    if x is None:
        x = -4.6 if kind == "observer" else 4.6
    if kind == "observer":
        details = {
            "head": {"skin": "#F2C9A0", "outline": "#3B2C1E", "ears": True},
            "hair": {"curl": True, "curl_turns": 2.4, "bald_sides": True},
            "glasses": {"shape": "round", "rim": "#3B2C1E", "rim_width": 5,
                        "lens": "#FFFFFF", "asymmetric": True, "bridge": True},
            "face": {"eyes": True, "eyebrows": True, "nose": "triangle", "cheeks": "#E8907A", "lens_shine": True, "chin_line": True,
                     "mouth": expression},
            "wardrobe": {
                "vest_left": "#F05A4A", "vest_right": "#EFC13B", "vest_pattern": "cream dots + stitch lines + pocket flaps", "socks": "#EFC13B", "shoe_shine": True,
                "seam": True, "buttons": 3, "collar": "#FFF6E8",
                "tie": "#4FA9A6", "shorts": "#4FA9A6", "sleeves": "vest",
            },
            "limbs": {"color": "#3B2C1E", "width": 12, "pivots": True,
                      "joints": ["#E04B3B", "#EFC13B"], "shoes": "#2A2018"},
            "hands": {"skin": "#F2C9A0", "fingers": True},
        }
        role = "protagonist"
    else:
        details = {
            "head": {"skin": "#E8C49C", "outline": "#3B2C1E", "ears": True},
            "hair": {"side_part": True, "color": "#3B2C1E"},
            "glasses": None,
            "face": {"eyes": True, "eyebrows": True, "nose": "line", "cheeks": "#E8907A", "chin_line": True,
                     "mouth": expression},
            "wardrobe": {"shirt": "#5C7EA8", "shirt_pattern": "gold/cream dots + diagonal stitch lines", "collar": "#FFF6E8", "mustard_stripe": True,
                         "trousers": "#3B2C1E"},
            "limbs": {"color": "#3B2C1E", "width": 12, "pivots": True,
                      "joints": ["#5C7EA8", "#EFC13B"], "shoes": "#2A2018"},
            "hands": {"skin": "#E8C49C", "fingers": True},
        }
        role = "rival"
    return {
        "id": kind, "role": role,
        "pose": pose, "expression": expression,
        "gaze": "up" if "look_up" in pose else "camera",
        "facing": "right" if kind == "observer" else "left",
        "position": [x, -0.85], "scale": scale,
        "idle": {"bob": 0.018, "phase": 0.0 if kind == "observer" else 1.7},
        "details": details,
    }


# State generators: p is progress inside the beat (0..1).
def state_for(beat, p):
    s = {
        "cam_zoom": 1.0 + 0.03 * p,
        "cam_pan_x": 0.0,
        "coin": None, "hand": None, "crown": None,
        "tokens": None, "money": None, "bars": None, "scale": None,
        "dice": None, "badge2x": None, "board": {"scale": 0.82},
        "trophy": None, "qmarks": None, "book": None, "char_motion": None, "extra": None,
        "twocoins": None, "go_arrow": None, "part2": None,
    }
    if beat == "F001":
        s["board"]["scale"] = lerp(0.45, 0.82, ease(p))
        s["cam_zoom"] = lerp(1.06, 1.02, ease(p))
    elif beat == "F002":
        s["rival_alpha"] = 1.0
    elif beat == "F004":
        s["trophy"] = {"y": lerp(1.1, 0.95, ease(p)), "alpha": ease(min(1, p / 0.4))}
    elif beat == "F005":
        t = lerp(0.05, 0.95, ease(p))
        s["tokens"] = {"you_t": t, "rival_t": t}
    elif beat == "F006":
        s["qmarks"] = {"bob": 0.08 * math.sin(p * math.pi * 2)}
    elif beat == "F007":
        s["book"] = {"open": lerp(4, 20, ease(p))}
    elif beat == "F008":
        s["tokens"] = {"you_t": 0.18, "rival_t": 0.82}
        s["cam_zoom"] = lerp(1.0, 1.08, ease(p))
    elif beat == "F009":
        s["money"] = {"you": lerp(4, 5, p), "rival": lerp(4, 5, p)}
    elif beat == "F010":
        s["dice"] = {"spin": p * 1.2, "values": [5, 3, 6]}
        s["cam_zoom"] = lerp(1.0, 1.05, p)
    elif beat == "F011":
        s["scale"] = {"tilt": 1.2 * math.sin(p * math.pi * 2)}
        s["cam_zoom"] = lerp(1.0, 1.06, p)
    elif beat == "F012":
        s["hand"] = {"y": lerp(-1.4, -0.05, ease(min(1, p / 0.7))),
                     "alpha": ease(min(1, p / 0.5))}
    elif beat == "F013":
        s["coin"] = {"x": 0.0, "y": 0.55, "angle": 0.0,
                     "scale": lerp(0.55, 0.85, ease(p))}
        s["cam_zoom"] = lerp(1.03, 1.08, ease(p))
    elif beat == "F014":
        s["coin"] = {"x": 0.0, "y": lerp(-0.3, 3.1, ease(min(1, p / 0.85))),
                     "angle": p * 2.6, "scale": 0.42}
        s["cam_zoom"] = lerp(1.0, 1.04, p)
    elif beat == "F015":
        s["coin"] = {"x": 0.0, "y": 3.2 + 0.06 * math.sin(p * 6), "angle": 0.0,
                     "scale": 0.26}
    elif beat == "F016":
        s["twocoins"] = {"alpha": ease(min(1, p / 0.35))}
    elif beat == "F017":
        s["coin"] = {"x": 0.0, "y": 1.0 + 0.04 * math.sin(p * 6), "angle": 0.0,
                     "scale": 0.6}
        s["cam_zoom"] = lerp(1.02, 1.08, p)
    elif beat == "F018":
        s["coin"] = {"x": 0.0, "y": lerp(2.9, -1.45, ease(min(1, p / 0.45))),
                     "angle": 0.0, "scale": 0.3}
        s["crown"] = {"alpha": ease(max(0, (p - 0.55) / 0.3))}
    elif beat == "F019":
        s["scale"] = {"tilt": lerp(0, 18, ease(p))}
        s["cam_zoom"] = lerp(1.0, 1.07, p)
    elif beat == "F020":
        s["money"] = {"you": lerp(4, 8, ease(p)), "rival": 4}
    elif beat == "F021":
        s["money"] = {"you": 8, "rival": 4}
        s["badge2x"] = {"alpha": ease(min(1, p / 0.35))}
    elif beat == "F022":
        s["dice"] = {"spin": 0.0, "values": [4, 6, 3]}
        s["cam_zoom"] = lerp(1.0, 1.07, p)
    elif beat == "F023":
        s["dice"] = {"spin": p * 1.8, "values": [5, 2, 4]}
        s["cam_zoom"] = lerp(1.0, 1.05, p)
    elif beat == "F024":
        s["tokens"] = {"you_t": lerp(0.02, 0.92, ease(p)), "rival_t": 0.82}
        s["go_arrow"] = {"alpha": ease(min(1, p / 0.3))}
    elif beat == "F025":
        s["money"] = {"you": 7, "rival": 3}
    elif beat == "F026":
        s["bars"] = {"you": lerp(1.2, 2.9, ease(p)), "rival": lerp(1.2, 1.5, ease(p))}
    elif beat == "F027":
        s["bars"] = {"you": lerp(2.6, 3.3, ease(p)), "rival": lerp(1.1, 0.9, ease(p))}
        s["money"] = {"you": lerp(4, 6, p), "rival": 2}
    elif beat == "F028":
        s["money"] = {"you": 10, "rival": 2}
        s["cam_zoom"] = lerp(1.0, 1.05, p)
    elif beat == "F029":
        s["cam_zoom"] = lerp(1.02, 1.06, ease(p))
        s["hmm_bob"] = 0.04 * math.sin(p * 6)
    elif beat == "F030":
        s["part2"] = {"slide": lerp(0.0, 1.0, ease(p)),
                      "alpha": ease(min(1, p / 0.3))}
        s["cam_zoom"] = lerp(1.0, 1.06, p)

    _ex = EXPRESSIONS
    # --- real character motion per beat (degrees / world offsets) ---
    def _cm(oh=0.0, rh=0.0, oar=0.0, oal=0.0, rar=0.0, ral=0.0, ol=(0,0), rl=(0,0)):
        oe, re_ = _ex.get(beat, ("neutral","neutral"))
        return {"obs_head": oh, "riv_head": rh, "obs_arm_r": oar, "obs_arm_l": oal,
                "riv_arm_r": rar, "riv_arm_l": ral, "obs_look": list(ol), "riv_look": list(rl),
                "observer_expr": oe, "rival_expr": re_}
    _wave = 14 * math.sin(p * math.pi * 4)
    if beat == "F001":
        s["char_motion"] = _cm(oh=3*math.sin(p*6.28), ol=(0.05,0.02), oar=8*math.sin(p*6.28))
        s["extra"] = {"sparkles": ease(min(1,p/0.5)), "board_glow": ease(p)}
    elif beat == "F002":
        s["char_motion"] = _cm(oh=-4, oar=-35-10*math.sin(p*12), rl=(-0.06,0.02))  # observer waves/points, rival slides in (animator)
        s["extra"] = {"door_open": ease(p), "sparkles": ease(min(1,p/0.4))}
    elif beat == "F003":
        s["char_motion"] = _cm(oh=3*math.sin(p*6.28+1), rh=-3*math.sin(p*6.28), ol=(0.06,0), rl=(-0.06,0))
        s["extra"] = {"table_shadow": ease(p)}
    elif beat == "F004":
        s["char_motion"] = _cm(oh=-6, rh=4, oar=-50, ol=(0,0.06))
        s["extra"] = {"confetti": ease(min(1,p/0.6)), "sparkles": ease(min(1,p/0.5))}
    elif beat == "F005":
        s["char_motion"] = _cm(oh=5*math.sin(p*12), rh=-5*math.sin(p*12), oal=10*math.sin(p*12), ral=-10*math.sin(p*12))
        s["extra"] = {"speed_lines": ease(p)}
    elif beat == "F006":
        s["char_motion"] = _cm(oh=6, rh=-6, ol=(0.08,0.01), rl=(-0.08,0.01), oar=5*math.sin(p*6.28))
        s["extra"] = {"awkward_dots": ease(min(1,p/0.4))}
    elif beat == "F007":
        s["char_motion"] = _cm(oh=7, rh=7, ol=(0,0.05), rl=(0,0.05))
        s["extra"] = {"pages": ease(p)}
    elif beat == "F008":
        s["char_motion"] = _cm(oh=4*math.sin(p*6.28), rh=4*math.sin(p*6.28+2))
        s["extra"] = {"board_spin_glow": ease(p)}
    elif beat == "F009":
        s["char_motion"] = _cm(oar=-20, rar=20, oh=3*math.sin(p*6.28))
        s["extra"] = {"coin_sparkles": ease(p)}
    elif beat == "F010":
        s["char_motion"] = _cm(oh=8*math.sin(p*12), ol=(0,0.07), oar=-25)
        s["extra"] = {"dice_trail": ease(p)}
    elif beat == "F011":
        s["char_motion"] = _cm(oh=4*math.sin(p*6.28), rh=-4*math.sin(p*6.28))
        s["extra"] = {"feather": 0.5+0.5*math.sin(p*6.28)}
    elif beat == "F012":
        s["char_motion"] = _cm(oh=-5, ol=(0,0.08), oar=-30, rh=3)
        s["extra"] = {"spotlight": ease(min(1,p/0.5)), "dust": ease(p)}
    elif beat == "F013":
        s["char_motion"] = _cm(oh=6, rh=6, ol=(0,0.09), rl=(0,0.09))
        s["extra"] = {"lens_glint": ease(p), "ring_pulse": ease(p)}
    elif beat == "F014":
        s["char_motion"] = _cm(oh=-8, rh=-8, ol=(0,0.10), rl=(0,0.10), oar=-15)
        s["extra"] = {"motion_arcs": ease(p), "wind_lines": ease(p)}
    elif beat == "F015":
        s["char_motion"] = _cm(oh=-10, rh=-10, ol=(0,0.10), rl=(0,0.10))
        s["extra"] = {"stars": ease(p), "slow_dust": ease(p)}
    elif beat == "F016":
        s["char_motion"] = _cm(oh=5*math.sin(p*12), rh=-5*math.sin(p*12), ol=(0.05,0.05), rl=(-0.05,0.05))
        s["extra"] = {"vs_glow": ease(p)}
    elif beat == "F017":
        s["char_motion"] = _cm(oh=-3, rh=3, ol=(0,0.08), rl=(0,0.08))
        s["extra"] = {"freeze_rings": ease(p), "sparkles": ease(min(1,p/0.5))}
    elif beat == "F018":
        s["char_motion"] = _cm(oh=-5, rh=8, oar=-45, rar=15, ol=(0,0.04))
        s["extra"] = {"confetti": ease(min(1,p/0.5)), "crown_sparkles": ease(p)}
    elif beat == "F019":
        s["char_motion"] = _cm(oh=7, rh=-4, ol=(0.06,0.05))
        s["extra"] = {"crack_lines": ease(p), "gloom": ease(p)}
    elif beat == "F020":
        s["char_motion"] = _cm(oar=-30, rh=6, oh=-3)
        s["extra"] = {"money_rain": ease(p), "sparkles": ease(p)}
    elif beat == "F021":
        s["char_motion"] = _cm(oar=-40, ol=(0.04,0.03))
        s["extra"] = {"vs_arrow": ease(p), "sparkles": ease(p)}
    elif beat == "F022":
        s["char_motion"] = _cm(oh=6, ol=(0,0.06), oar=-20, rar=20)
        s["extra"] = {"dice_sparkles": ease(p)}
    elif beat == "F023":
        s["char_motion"] = _cm(oh=5*math.sin(p*12), rh=-4*math.sin(p*12), oar=-25+10*math.sin(p*12))
        s["extra"] = {"motion_arcs": ease(p), "speed_lines": ease(p)}
    elif beat == "F024":
        s["char_motion"] = _cm(oar=-35, oh=-4, ol=(0.07,0.02))
        s["extra"] = {"go_sparkles": ease(p), "arrow_glow": ease(p)}
    elif beat == "F025":
        s["char_motion"] = _cm(oar=-45, rar=10, oh=-4)
        s["extra"] = {"money_rain": ease(p), "confetti": ease(min(1,p/0.6))}
    elif beat == "F026":
        s["char_motion"] = _cm(oh=4*math.sin(p*6.28), rh=-5, ol=(0.05,0.03))
        s["extra"] = {"bar_glow": ease(p), "rising_arrows": ease(p)}
    elif beat == "F027":
        s["char_motion"] = _cm(oar=-20+12*math.sin(p*12), oh=3*math.sin(p*12))
        s["extra"] = {"clock_hands": ease(p), "time_sparkles": ease(p)}
    elif beat == "F028":
        s["char_motion"] = _cm(oh=-4, rh=6, oar=-30)
        s["extra"] = {"unequal_glow": ease(p), "crack_lines": ease(p)}
    elif beat == "F029":
        s["char_motion"] = _cm(oh=6, rh=3, oar=-55, ol=(0.03,0.04))
        s["extra"] = {"hmm_bubble": ease(p), "question_marks": ease(p)}
    elif beat == "F030":
        s["char_motion"] = _cm(oh=3*math.sin(p*6.28), oar=-20, ol=(0.06,0.02))
        s["extra"] = {"transition_stars": ease(p), "arrow_trail": ease(p)}
    return s


def props_for(beat):
    base = [
        {"type": "teal_room_wall"},
        {"type": "teal_floor"},
        {"type": "room_corner_line"},
        {"type": "hanging_lamp"},
        {"type": "paper_sheets_on_floor"},
        {"type": "paper_texture"},
        {"type": "glow"},
    ]
    props = {
        "F001": ["board"], "F002": ["board"], "F003": ["board"],
        "F004": ["board", "trophy"], "F005": ["board", "tokens"],
        "F006": ["board", "qmarks"], "F007": ["board", "book"],
        "F008": ["board", "tokens"], "F009": ["board", "money"],
        "F010": ["board", "dice", "skill"],
        "F011": ["board", "scale"], "F012": ["board", "hand", "coin"],
        "F013": ["board", "coin"], "F014": ["board", "coin", "trails"],
        "F015": ["board", "coin"], "F016": ["board", "twocoins"],
        "F017": ["board", "coin", "persian_text"],
        "F018": ["board", "coin", "crown"],
        "F019": ["board", "scale"], "F020": ["board", "money"],
        "F021": ["board", "money", "badge2x"], "F022": ["board", "dice"],
        "F023": ["board", "dice"], "F024": ["board", "tokens", "go_arrow"],
        "F025": ["board", "money", "plus_money"],
        "F026": ["bars"], "F027": ["bars", "money"],
        "F028": ["board", "money"],
        "F029": ["board", "hmm_text"], "F030": ["board", "part2"],
    }[beat]
    out = base + [{"type": t} for t in props]
    return out


def overlays_for(beat):
    if beat == "F017":
        return [
            {"type": "title", "text": "\u0634\u06cc\u0631 \u06cc\u0627 \u062e\u0637\u061f",
             "position": [0, 2.55], "size": 64, "color": "#3B2C1E"},
            {"type": "subtitle", "text": "HEADS OR TAILS?", "position": [0, 2.1],
             "size": 24, "color": "#3B2C1E"},
        ]
    if beat == "F021":
        return [{"type": "badge", "text": "2X", "position": [-3.2, 0.55],
                 "size": 46, "color": "#3B2C1E"}]
    if beat == "F025":
        return [
            {"type": "label", "text": "+$200", "position": [-3.2, 0.7],
             "size": 40, "color": "#3E7D4C"},
            {"type": "label", "text": "+$100", "position": [3.4, 0.7],
             "size": 30, "color": "#5C7EA8"},
        ]
    if beat == "F026":
        return [{"type": "title", "text": "WEALTH GAP", "position": [0, 1.6],
                 "size": 40, "color": "#3B2C1E"}]
    if beat == "F027":
        return [{"type": "title", "text": "TIME...", "position": [0, 1.9],
                 "size": 32, "color": "#3B2C1E"}]
    if beat == "F029":
        return [{"type": "label", "text": "HMM...", "position": [3.6, 1.5],
                 "size": 40, "color": "#3B2C1E"}]
    return []


def build_second(index, beat, beat_index, beat_first, beat_count):
    per_sec = AUDIO_TOTAL / 117.0
    t_local = (index - beat_first) * per_sec
    duration = per_sec
    p = (index - beat_first + 0.5) / beat_count
    obs_on, rival_on = CAST.get(beat, (False, False))
    obs_expr, rival_expr = EXPRESSIONS.get(beat, ("neutral", "neutral"))
    obs_pose, rival_pose = POSES.get(beat, ("stand", "stand"))
    chars = []
    if obs_on:
        chars.append(character("observer", obs_expr, obs_pose))
    if rival_on:
        chars.append(character("rival", rival_expr, rival_pose))
    shot = SHOTS.get(beat, ("medium", "medium", "eye_level", "center"))
    return {
        "schema_version": 2,
        "scene_id": f"second_{index:03d}",
        "audio_timestamp": round(index * per_sec, 3),
        "duration": round(duration, 4),
        "frame_rate": 30,
        "beat": {
            "id": beat, "index": beat_index, "title": TITLES[beat],
            "start": round(beat_first * per_sec, 3),
            "end": round((beat_first + beat_count) * per_sec, 3),
            "local_time": round(t_local, 3),
            "progress": round(p, 3),
            "seconds_in_beat": beat_count,
        },
        "narration": {
            "text": NARRATION[beat],
            "language": "en",
            "source_audio": "part-1.wav",
            "audio_position": round(index * per_sec, 2),
        },
        "shot": {
            "type": shot[0], "framing": shot[1],
            "angle": shot[2], "focus": shot[3],
        },
        "composition": {
            "layers": ["background", "shadow", "board", "props", "characters", "overlays"],
            "horizon": -1.1, "negative_space": "upper",
            "safe_area": {"x": [-6.4, 6.4], "y": [-3.2, 3.2]},
        },
        "background": {
            "base": "#2F7C86", "wall": "#2F7C86", "floor": "#256A73",
            "room": {"floor_line_y": -2.95, "corner_x": 4.2, "baseboard": "#1F5E66"},
            "texture": "teal print texture (faint vertical + horizontal lines)",
            "lamp": {"type": "articulated hanging lamp", "position": [-4.2, 2.8], "opacity": 0.55},
            "papers_on_floor": [{"position": [-2.4, -3.35], "angle_deg": 8}, {"position": [2.7, -3.55], "angle_deg": -14}, {"position": [1.6, -2.95], "angle_deg": 22}, {"position": [5.8, -3.45], "angle_deg": -5}],
            "glow": {"position": [0, -0.8], "color": "#FFF6DA", "opacity": 0.10},
        },
        "characters": chars,
        "props": props_for(beat),
        "state": state_for(beat, p),
        "camera": {
            "movement": "slow_push" if p < 0.99 else "hold",
            "zoom": round(state_for(beat, p)["cam_zoom"], 4),
            "pan_x": 0.0,
        },
        "lighting": {
            "key": "top_left", "shadow": 0.10,
            "ambient": "#FFF8E8", "contrast": "soft",
        },
        "overlays": overlays_for(beat),
        "transition": {
            "in": "fade" if index == beat_first else "none",
            "in_duration": 0.42 if index == beat_first else 0.0,
            "out": "cut",
        },
        "render": {
            "detail": "high",
            "outline": 3.2,
            "joint_pivots": True,
            "caption_size": 26,
            "antialias": True,
        },
    }


def main():
    SECONDS_DIR.mkdir(parents=True, exist_ok=True)
    total = sum(n for _, n in BEAT_LENGTHS)
    index = 0
    manifest_beats = []
    for beat_index, (beat, count) in enumerate(BEAT_LENGTHS, start=1):
        start = index
        for k in range(count):
            data = build_second(index, beat, beat_index, start, count)
            with open(SECONDS_DIR / f"second_{index:03d}.json", "w",
                      encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            index += 1
        manifest_beats.append({
            "id": beat, "title": TITLES[beat], "index": beat_index,
            "first_second": start, "last_second": start + count - 1,
            "seconds": count,
        })
    manifest = {
        "schema_version": 2,
        "project": "monopoly-part1",
        "audio": "part-1.wav",
        "audio_duration": AUDIO_TOTAL,
        "fps": 30,
        "total_seconds": total,
        "beats": manifest_beats,
    }
    with open("scene_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"Wrote {total} second files and scene_manifest.json.")


if __name__ == "__main__":
    main()
