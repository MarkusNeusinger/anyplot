""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Created: 2027-01-01
"""

import os
import re

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.interpolate import CubicSpline


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants: the tune's name, origin, key and time signature (set these for your melody)
TUNE = "Frère Jacques"
ORIGIN = "Traditional, France"
KEY = "F major"
TIME_SIGNATURE = (4, 4)  # quarter notes per measure over the note that counts

# Constants: rules of treble-clef notation that hold for any melody
MEASURES_PER_STAFF = 4
LETTER_STEPS = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}
KEY_FIFTHS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7, "F": -1, "Bb": -2, "Eb": -3}
KEY_FIFTHS.update({"Ab": -4, "Db": -5, "Gb": -6, "Cb": -7})
SHARP_ORDER = [("F", 8), ("C", 5), ("G", 9), ("D", 6), ("A", 3), ("E", 7), ("B", 4)]  # letter, staff step
FLAT_ORDER = [("B", 4), ("E", 7), ("A", 3), ("D", 6), ("G", 2), ("C", 5), ("F", 1)]
LENGTH_NAMES = {4: "whole", 3: "dotted half", 2: "half", 1.5: "dotted quarter", 1: "quarter", 0.75: "dotted eighth"}
LENGTH_NAMES[0.5] = "eighth"
SIGN_TEXT = {1: "♯", -1: "♭", 0: ""}
# Glyph outlines in staff steps (half a line distance): (stroke layer, points) around the glyph's anchor
ACCIDENTAL_SHAPES = {
    1: [
        ("glyph", [(-0.35, -2.6), (-0.35, 2.3)]),
        ("glyph", [(0.35, -2.3), (0.35, 2.6)]),
        ("bar", [(-0.8, -0.95), (0.8, -0.35)]),
        ("bar", [(-0.8, 0.45), (0.8, 1.05)]),
    ],
    -1: [
        ("glyph", [(-0.45, 3.6), (-0.45, -1.0)]),
        (
            "glyph",
            [
                (-0.45, 0.2),
                (-0.1, 0.7),
                (0.3, 0.95),
                (0.62, 0.8),
                (0.7, 0.35),
                (0.45, -0.25),
                (0.0, -0.7),
                (-0.45, -1.0),
            ],
        ),
    ],
    0: [
        ("glyph", [(-0.35, 2.6), (-0.35, -0.9)]),
        ("glyph", [(0.35, 0.9), (0.35, -2.6)]),
        ("bar", [(-0.35, 0.3), (0.35, 0.75)]),
        ("bar", [(-0.35, -0.75), (0.35, -0.3)]),
    ],
}
REST_SHAPES = {  # anchored on the middle line
    4: [("block", [(-0.75, 1.5), (0.75, 1.5)])],
    2: [("block", [(-0.75, 0.5), (0.75, 0.5)])],
    1: [("flag", [(-0.35, 3.0), (0.45, 1.9), (-0.3, 0.9), (0.45, -0.3), (-0.2, -0.6), (0.25, -1.6)])],
    0.5: [("dot", [(-0.35, 1.0), (-0.34, 1.0)]), ("flag", [(-0.35, 0.9), (0.15, 0.6), (0.55, 1.3), (-0.05, -1.6)])],
}
DIGIT_SHAPES = {  # time signature digits, two spaces high, centred on their half of the staff
    2: [
        ("digit", [(-0.95, 1.15), (-0.55, 1.7), (0.0, 1.9), (0.6, 1.75), (0.9, 1.25), (0.85, 0.6), (0.4, 0.0)]),
        ("digit", [(0.4, 0.0), (-0.35, -0.75), (-1.0, -1.9), (1.05, -1.9)]),
    ],
    3: [
        ("digit", [(-0.9, 1.35), (-0.4, 1.85), (0.3, 1.9), (0.8, 1.5), (0.8, 0.75), (0.35, 0.25), (-0.25, 0.15)]),
        ("digit", [(0.35, 0.1), (0.9, -0.4), (0.95, -1.2), (0.5, -1.8), (-0.2, -1.95), (-0.95, -1.45)]),
    ],
    4: [("digit", [(0.6, -1.95), (0.6, 1.95), (-1.05, -0.65), (1.15, -0.65)])],
}
# Treble clef as one smooth curve: the curl circles the G line (step 2), the loop rises above the top line
CLEF_POINTS = [
    (1.05, 2.9),
    (0.35, 2.4),
    (0.75, 1.3),
    (1.75, 1.6),
    (2.0, 3.0),
    (1.2, 4.3),
    (-0.1, 3.6),
    (-0.55, 1.6),
    (0.3, -0.1),
    (1.6, -0.2),
    (2.55, 0.8),
    (2.5, 2.9),
    (1.3, 5.4),
    (0.5, 7.6),
    (0.6, 9.9),
    (1.15, 11.35),
    (1.75, 11.2),
    (1.75, 9.9),
    (1.15, 8.0),
    (0.9, 5.0),
    (1.35, 0.0),
    (1.5, -2.2),
    (0.95, -3.1),
    (0.2, -2.8),
    (0.35, -2.0),
]


def parse_pitch(pitch):
    """Letter, alteration (+1 sharp, -1 flat), octave and staff step (E4 = 0) of a pitch name, or None."""
    found = re.match(r"\s*([A-G])([#b♯♭]?)(-?\d)", pitch) if isinstance(pitch, str) else None
    if found is None:
        return None
    letter, sign, octave = found.groups()
    alter = {"#": 1, "♯": 1, "b": -1, "♭": -1, "": 0}[sign]
    return letter, alter, int(octave), 7 * int(octave) + LETTER_STEPS[letter] - 30


# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
# Frère Jacques in F major, a round whose every phrase is sung twice (repeats written out)
phrases = [
    [(1, "F4", 1), (2, "G4", 1), (3, "A4", 1), (4, "F4", 1)],
    [(1, "A4", 1), (2, "Bb4", 1), (3, "C5", 2)],
    [(1, "C5", 0.5), (1.5, "D5", 0.5), (2, "C5", 0.5), (2.5, "Bb4", 0.5), (3, "A4", 1), (4, "F4", 1)],
    [(1, "F4", 1), (2, "C4", 1), (3, "F4", 2)],
]
rows = [
    (2 * i + repeat + 1, beat, pitch, length)
    for i, phrase in enumerate(phrases)
    for repeat in range(2)
    for beat, pitch, length in phrase
]
df = pd.DataFrame(rows, columns=[MEASURE, BEAT, PITCH, DURATION])

# Plot: everything below is derived from df and the constants above
events = df.dropna(subset=[MEASURE, BEAT, DURATION]).sort_values([MEASURE, BEAT], kind="stable")
measure_order = list(pd.unique(events[MEASURE]))
n_staves = max(1, -(-len(measure_order) // MEASURES_PER_STAFF))
fifths = KEY_FIFTHS[KEY.split()[0]]
key_signature = SHARP_ORDER[:fifths] if fifths > 0 else FLAT_ORDER[:-fifths]
key_alter = {letter: 1 if fifths > 0 else -1 for letter, _ in key_signature}

# One record per note or rest: staff step, accidental to print, length parts, width of its slot
records = []
for measure, bar in events.groupby(MEASURE, sort=False):
    in_force = {}  # accidentals inside this measure, per letter and octave
    for beat, pitch, length in zip(bar[BEAT], bar[PITCH], bar[DURATION], strict=True):
        dotted = any(np.isclose(length, 1.5 * b) for b in (2, 1, 0.5))
        base = length / 1.5 if dotted else length
        rec = {
            "measure": measure,
            "beat": beat,
            "length": length,
            "dotted": dotted,
            "base": base,
            "sign": None,
            "step": np.nan,
        }
        parsed = parse_pitch(pitch)
        rec["rest"] = parsed is None  # an empty pitch is a rest
        if parsed is not None:
            letter, alter, octave, step = parsed
            current = in_force.get((letter, octave), key_alter.get(letter, 0))
            rec["sign"] = alter if alter != current else None
            in_force[(letter, octave)] = alter
            rec.update(letter=letter, alter=alter, octave=octave, step=step)
        rec["slot"] = 2.4 + 2.2 * np.sqrt(length) + (1.6 if rec["sign"] is not None else 0) + (0.9 if dotted else 0)
        records.append(rec)
notes = pd.DataFrame(records)
notes["staff"] = [measure_order.index(m) // MEASURES_PER_STAFF for m in notes["measure"]]
notes["up"] = notes["rest"] | (notes["step"] < 4)

# Eighth notes starting on a whole beat and on the half beat after it share a beam
notes["beam"] = -1
for i in range(len(notes) - 1):
    a, b = notes.iloc[i], notes.iloc[i + 1]
    pair = not (a["rest"] or b["rest"]) and a["base"] == 0.5 == b["base"] and not (a["dotted"] or b["dotted"])
    if pair and a["measure"] == b["measure"] and a["beat"] % 1 == 0 and np.isclose(b["beat"], a["beat"] + 0.5):
        far = max((a["step"], b["step"]), key=lambda s: abs(s - 4))
        tie = abs(a["step"] - 4) == abs(b["step"] - 4) and (a["step"] - 4) * (b["step"] - 4) < 0
        notes.loc[[i, i + 1], "up"] = far < 4 and not tie
        notes.loc[[i, i + 1], "beam"] = i

# Vertical layout: every staff gets the same room above and below, so the gaps are even
pitched = notes[~notes["rest"]]
tips = np.where(pitched["up"], pitched["step"] + 7, pitched["step"] - 7)
low = min(-1.0, float(np.min(np.append(tips, pitched["step"] - 1)))) if len(pitched) else -1.0
high = max(11.6, float(np.max(np.append(tips, pitched["step"] + 1)))) if len(pitched) else 11.6
names_y = low - 2.6
staff_gap = high - names_y + 2.2
base_y = {s: (n_staves - 1 - s) * staff_gap for s in range(n_staves)}
credit_y = base_y[0] + high + 1.2
y_min, y_max = names_y - 1.6, credit_y + 2.4

# Canvas maths: pygal keeps 2 % padding inside the plot box; equal units on x and y keep heads round
title = f"{TUNE} · sheet-music-melody · python · pygal · anyplot.ai"
title_size = round(66 * min(1.0, 67 / len(title)))
margin, spacing = 30, 30
view_w = (3200 - 2 * margin) / 1.04
view_h = (1800 - 2 * margin - spacing - title_size) / 1.04
px = view_h / (y_max - y_min)  # pixels per staff step
x_max = view_w / px
staff_left, staff_right = 0.8, x_max - 0.8

# Horizontal layout: slots scaled so that each staff is filled from its header to its end
layer_names = ("thin", "ring", "fill", "beam", "flag", "dot", "glyph", "bar", "block", "final", "digit")
layers = {name: [] for name in layer_names}
texts = {"names": [], "numbers": [], "credit": []}
hover = []
text_size = 42


def add_shape(shape, x0, y0):
    """Place a glyph outline from ACCIDENTAL_SHAPES, REST_SHAPES or DIGIT_SHAPES at (x0, y0)."""
    for layer, points in shape:
        layers[layer].extend([(x0 + dx, y0 + dy) for dx, dy in points] + [None])


def text_at(x, y, text, align):
    """A printed value with its baseline at (x, y): pygal draws it one font size right of and 4/3 below its point."""
    shift = text_size + {"left": 0, "center": 0.3, "right": 0.56}[align] * text_size * len(text)
    return {"value": (x - shift / px, y + text_size * 4 / 3 / px), "formatter": lambda _: text}


clef = np.array(CLEF_POINTS)
t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(clef, axis=0).T))])
clef_curve = CubicSpline(t, clef, axis=0)(np.linspace(0, t[-1], 240))
notes["x"] = np.nan
measure_end = {}
for s in range(n_staves):
    y0 = base_y[s]
    header = 5.2 + 1.4 * len(key_signature) + (0.8 if key_signature else 0) + (3.6 if s == 0 else 0)
    staff = notes[notes["staff"] == s]
    raw = staff.groupby("measure", sort=False)["slot"].sum() + 2.8
    scale = (staff_right - staff_left - header - 2.0) / raw.sum()
    x = staff_left + header
    for measure, width in raw.items():
        slots = staff[staff["measure"] == measure]
        starts = x + scale * (1.6 + slots["slot"].cumsum() - slots["slot"])
        extra = np.where(slots["sign"].notna(), 1.6, 0)
        notes.loc[slots.index, "x"] = starts + scale * extra + 1.5
        x += scale * width
        measure_end[measure] = x
    for line in range(5):
        layers["thin"].extend([(staff_left, y0 + 2 * line), (staff_right, y0 + 2 * line), None])
    layers["glyph"].extend([(staff_left + 0.7 + cx, y0 + cy) for cx, cy in clef_curve] + [None])
    for i, (letter, step) in enumerate(key_signature):
        add_shape(ACCIDENTAL_SHAPES[key_alter[letter]], staff_left + 5.4 + 1.4 * i, y0 + step)
    if s == 0:
        for value, centre in zip(TIME_SIGNATURE, (6, 2), strict=True):
            add_shape(DIGIT_SHAPES[value], staff_left + header - 2.0, y0 + centre)
    else:
        texts["numbers"].append(
            text_at(staff_left + 0.2, y0 + 10.4, f"{measure_order[s * MEASURES_PER_STAFF]:g}", "left")
        )

# Bar lines: thin between measures, a thin and a thick line at the end of the piece
for k, measure in enumerate(measure_order):
    s = k // MEASURES_PER_STAFF
    y0 = base_y[s]
    end = staff_right if (k + 1) % MEASURES_PER_STAFF == 0 or k == len(measure_order) - 1 else measure_end[measure]
    if k == len(measure_order) - 1:
        layers["final"].extend([(end - 0.4, y0), (end - 0.4, y0 + 8), None])
        end -= 1.5
    layers["thin"].extend([(end, y0), (end, y0 + 8), None])

# Notes and rests
rx, ry, tilt = 1.3, 0.93, 0.35
angle = np.linspace(0, 2 * np.pi, 48)
stem_tip = {}
for i, note in notes.iterrows():
    y0 = base_y[note["staff"]]
    hx = note["x"]
    where = f"measure {note['measure']:g} · beat {note['beat']:g}"
    length_name = LENGTH_NAMES.get(note["length"], f"{note['length']:g} quarter notes")
    if note["rest"]:
        add_shape(REST_SHAPES.get(note["base"], REST_SHAPES[1]), hx, y0 + 4)
        if note["dotted"]:
            layers["dot"].extend([(hx + 1.5, y0 + 5), (hx + 1.51, y0 + 5), None])
        hover.append({"value": (hx, y0 + 4), "label": f"{length_name} rest · {where}"})
        continue
    hy = y0 + note["step"]
    hollow = note["base"] >= 2
    inset = 0.15 if hollow else ry / 2
    ex, ey = (rx - inset) * np.cos(angle), (ry - inset) * np.sin(angle)
    head = list(
        zip(hx + ex * np.cos(tilt) - ey * np.sin(tilt), hy + ex * np.sin(tilt) + ey * np.cos(tilt), strict=True)
    )
    layers["ring" if hollow else "fill"].extend(head + [None])
    for ledger in [*range(-2, int(note["step"]) - 1, -2), *range(10, int(note["step"]) + 1, 2)]:
        layers["thin"].extend([(hx - 1.9, y0 + ledger), (hx + 1.9, y0 + ledger), None])
    if note["sign"] is not None:
        add_shape(ACCIDENTAL_SHAPES[note["sign"]], hx - 2.9, hy)
    if note["dotted"]:
        dot_y = hy + (1 if note["step"] % 2 == 0 else 0)
        layers["dot"].extend([(hx + 2.0, dot_y), (hx + 2.01, dot_y), None])
    if note["base"] < 4:
        side = 1 if note["up"] else -1
        stem_tip[i] = (hx + side * 1.18, hy + side * 7)
    name = f"{note['letter']}{SIGN_TEXT[note['alter']]}"
    texts["names"].append(text_at(hx, y0 + names_y, name, "center"))
    hover.append({"value": (hx, hy), "label": f"{name}{note['octave']} · {length_name} · {where}"})

# Stems, beams and flags
for i, (sx, tip) in stem_tip.items():
    note = notes.loc[i]
    side = 1 if note["up"] else -1
    beam = note["beam"]
    if beam >= 0:
        (x1, t1), (x2, t2) = stem_tip[beam], stem_tip[beam + 1]
        slope = np.clip(t2 - t1, -1.5, 1.5)
        start = max(t1, t2 - slope) if side == 1 else min(t1, t2 - slope)
        tip = start + slope * (sx - x1) / (x2 - x1)
        if i == beam:
            layers["beam"].extend([(x1, start - side * 0.55), (x2, start + slope - side * 0.55), None])
    hy = base_y[note["staff"]] + note["step"]
    layers["thin"].extend([(sx, hy + side * 0.3), (sx, tip), None])
    if beam < 0 and note["base"] == 0.5:
        flag = [(0, 0), (0.5, -1.4), (1.5, -2.6), (1.8, -4.0), (1.2, -5.4)]
        layers["flag"].extend([(sx + fx, tip + side * fy) for fx, fy in flag] + [None])

texts["credit"].append(text_at(staff_right, credit_y, ORIGIN, "right"))

# Style: notation in ink, one pygal XY series per stroke weight (in staff steps)
widths = {"thin": 0.13, "ring": 0.3, "fill": ry, "beam": 1.1, "flag": 0.42, "dot": 0.75}
widths.update({"glyph": 0.26, "bar": 0.55, "block": 1.0, "final": 0.8, "digit": 0.62})
text_colors = {"names": INK_MUTED, "numbers": INK_MUTED, "credit": INK_SOFT}
colors = [INK] * len(layers) + [INK] + list(text_colors.values())

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=colors,
    value_colors=colors,
    font_family="'DejaVu Sans', Helvetica, Arial, sans-serif",
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=text_size,
    tooltip_font_size=40,
    opacity="1",
    stroke_opacity="1",
    stroke_width="inherit",  # each line takes the width of its series' stroke_style
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    margin=margin,
    spacing=spacing,
    xrange=(0, x_max),
    range=(y_min, y_max),
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
)
for name, points in layers.items():
    cap = "butt" if name in ("beam", "block", "final") else "round"
    stroke = {"width": widths[name] * px, "linecap": cap, "linejoin": "round"}
    chart.add(None, points, stroke_style=stroke, show_dots=False, allow_interruptions=True)
hover_dots = [{**h, "formatter": lambda _: "", "node": {"opacity": 0}} for h in hover]
chart.add(None, hover_dots, stroke=False, dots_size=1.3 * px)
for name in text_colors:
    chart.add(None, texts[name], stroke=False, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
