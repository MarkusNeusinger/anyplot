""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-31
"""

import math
import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, PathPatch, Polygon, Rectangle
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from scipy.interpolate import splev, splprep


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — marks the measures that repeat the one before

# Constants: the tune's name, origin, key (fifths: -1 is one flat) and time signature (quarters per measure)
TUNE = "Frère Jacques"
ORIGIN = "Traditional, France"
KEY_FIFTHS = -1
BEATS_PER_MEASURE = 4
MEASURES_PER_STAFF = 4
WHOLE, HALF, QUARTER, EIGHTH = 4.0, 2.0, 1.0, 0.5  # note values in quarter notes
LETTERS = "CDEFGAB"
SHARP_ORDER = [("F", 8), ("C", 5), ("G", 9), ("D", 6), ("A", 3), ("E", 7), ("B", 4)]  # letter, half spaces
FLAT_ORDER = [("B", 4), ("E", 7), ("A", 3), ("D", 6), ("G", 2), ("C", 5), ("F", 1)]
# Treble clef as one smooth stroke in staff spaces (bottom line at 0, the G line at 1)
CLEF_POINTS = [
    (0.55, -1.05),
    (0.78, -1.45),
    (1.18, -1.42),
    (1.38, -0.95),
    (1.33, 0.1),
    (1.24, 1.5),
    (1.14, 3.0),
    (1.2, 4.2),
    (1.48, 5.0),
    (1.55, 5.75),
    (1.3, 6.05),
    (1.0, 5.65),
    (0.88, 4.85),
    (0.62, 3.85),
    (0.25, 2.95),
    (0.05, 2.0),
    (0.12, 1.0),
    (0.52, 0.25),
    (1.25, 0.03),
    (1.85, 0.45),
    (2.0, 1.2),
    (1.68, 1.78),
    (1.12, 1.78),
    (0.86, 1.32),
    (1.06, 0.95),
]

# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
phrases = [
    [(1, "F4", 1), (2, "G4", 1), (3, "A4", 1), (4, "F4", 1)],
    [(1, "A4", 1), (2, "Bb4", 1), (3, "C5", 2)],
    [(1, "C5", 0.5), (1.5, "D5", 0.5), (2, "C5", 0.5), (2.5, "Bb4", 0.5), (3, "A4", 1), (4, "F4", 1)],
    [(1, "F4", 1), (2, "C4", 1), (3, "F4", 2)],
]
rows = [
    (measure, beat, pitch, length)
    for measure, notes in enumerate([phrase for phrase in phrases for _ in range(2)], start=1)
    for beat, pitch, length in notes
]
df = pd.DataFrame(rows, columns=[MEASURE, BEAT, PITCH, DURATION])

# Plot: reads only df and the constants above
notes = df.dropna(subset=[MEASURE, BEAT, DURATION]).sort_values([MEASURE, BEAT], kind="stable")
measures = list(pd.unique(notes[MEASURE]))
n_staves = max(1, math.ceil(len(measures) / MEASURES_PER_STAFF))
key_order = SHARP_ORDER if KEY_FIFTHS > 0 else FLAT_ORDER
key_sig = key_order[: abs(KEY_FIFTHS)]
key_alter = {letter: (1 if KEY_FIFTHS > 0 else -1) for letter, _ in key_sig}

# Read every row into one event: position on the staff, printed sign, glyph and color
events = []
previous = None
for measure in measures:
    rows_m = notes[notes[MEASURE] == measure]
    signature = [(r[BEAT], str(r[PITCH]), r[DURATION]) for _, r in rows_m.iterrows()]
    repeat = signature == previous
    previous = signature
    held = {}
    for _, row in rows_m.iterrows():
        dur = float(row[DURATION])
        base = next((b for b in (WHOLE, HALF, QUARTER) if dur >= b - 1e-9), EIGHTH)
        found = re.fullmatch(r"\s*([A-Ga-g])([#b♯♭]?)(-?\d)\s*", str(row[PITCH])) if pd.notna(row[PITCH]) else None
        event = {
            "measure": measure,
            "beat": float(row[BEAT]),
            "dur": dur,
            "base": base,
            "dotted": dur >= 1.5 * base - 1e-9,
            "rest": found is None,
            "sign": None,
            "color": BRAND if repeat else INK,
        }
        if found:
            letter, mark, octave = found.group(1).upper(), found.group(2), int(found.group(3))
            alter = {"#": 1, "♯": 1, "b": -1, "♭": -1}.get(mark, 0)
            event["pos"] = (octave - 4) * 7 + LETTERS.index(letter) - LETTERS.index("E")
            current = held.get((letter, octave), key_alter.get(letter, 0))
            if alter != current:
                event["sign"] = {1: "sharp", -1: "flat", 0: "natural"}[alter]
                held[(letter, octave)] = alter
            event["name"] = letter + {1: "♯", -1: "♭", 0: ""}[alter]
        events.append(event)

# Page layout in staff spaces: 1 unit is the distance between two staff lines
TOP, SYSTEM, BOTTOM = 3.6, 12.5, 4.2
needed_h = TOP + 6.5 + (n_staves - 1) * SYSTEM + BOTTOM
world_w = max(54.0, needed_h * 16 / 9)
world_h = world_w * 9 / 16
staff_left, staff_right = 1.6, world_w - 1.6
offset = (world_h - needed_h) / 2
bases = [world_h - offset - TOP - 6.5 - i * SYSTEM for i in range(n_staves)]

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_facecolor(PAGE_BG)
ax.set_xlim(0, world_w)
ax.set_ylim(0, world_h)
ax.set_axis_off()
pt = 72 * 8 / world_w  # points per staff space

# Treble clef: a smoothed stroke, thick where it runs downward like a pen stroke
tck, _ = splprep(np.array(CLEF_POINTS).T, s=0, k=3)
cx, cy = splev(np.linspace(0, 1, 500), tck)
seg_dy = np.diff(cy) / np.maximum(np.hypot(np.diff(cx), np.diff(cy)), 1e-9)
clef_widths = (0.1 + 0.2 * np.clip(-seg_dy, 0, 1)) * pt


def draw_accidental(sign, x, y, color):
    """Sharp, flat or natural drawn from strokes, centered at (x, y)."""
    thin, thick = 0.09 * pt, 0.28 * pt
    if sign == "sharp":
        for dx in (-0.19, 0.19):
            ax.plot([x + dx, x + dx], [y - 1.25 + dx * 0.3, y + 1.25 + dx * 0.3], color=color, lw=thin)
        for dy in (-0.42, 0.42):
            ax.plot([x - 0.45, x + 0.45], [y + dy - 0.15, y + dy + 0.15], color=color, lw=thick, solid_capstyle="butt")
    elif sign == "natural":
        ax.plot([x - 0.2, x - 0.2], [y - 0.65, y + 1.35], color=color, lw=thin)
        ax.plot([x + 0.2, x + 0.2], [y - 1.35, y + 0.65], color=color, lw=thin)
        for dy in (-0.38, 0.38):
            ax.plot([x - 0.2, x + 0.2], [y + dy - 0.12, y + dy + 0.12], color=color, lw=thick, solid_capstyle="butt")
    else:
        ax.plot([x - 0.22, x - 0.22], [y - 0.5, y + 1.75], color=color, lw=thin * 1.3)
        t = np.linspace(0, 1, 40)
        bx = (1 - t) ** 3 * (x - 0.22) + 3 * (1 - t) ** 2 * t * (x + 0.55) + 3 * (1 - t) * t**2 * (x + 0.35)
        bx += t**3 * (x - 0.22)
        by = (1 - t) ** 3 * (y - 0.5) + 3 * (1 - t) ** 2 * t * (y - 0.05) + 3 * (1 - t) * t**2 * (y + 0.75)
        by += t**3 * (y + 0.12)
        ax.plot(bx, by, color=color, lw=thick * 0.75, solid_capstyle="round")


def draw_rest(base, x, y0, color, dotted):
    """Whole, half, quarter or eighth rest in the middle of the staff whose bottom line is y0."""
    if base >= WHOLE:
        ax.add_patch(Rectangle((x - 0.55, y0 + 2.5), 1.1, 0.5, color=color, lw=0))
    elif base >= HALF:
        ax.add_patch(Rectangle((x - 0.55, y0 + 2.0), 1.1, 0.5, color=color, lw=0))
    elif base >= QUARTER:
        zx = [x - 0.15, x + 0.3, x - 0.2, x + 0.25, x - 0.3, x - 0.25, x + 0.05]
        zy = [3.4, 2.75, 2.2, 1.55, 1.2, 0.8, 0.6]
        ax.plot(zx, [y0 + v for v in zy], color=color, lw=0.32 * pt, solid_joinstyle="round")
    else:
        ax.add_patch(Ellipse((x - 0.22, y0 + 2.55), 0.42, 0.42, color=color, lw=0))
        ax.plot([x - 0.22, x + 0.1, x + 0.38], [y0 + 2.35, y0 + 2.3, y0 + 2.6], color=color, lw=0.12 * pt)
        ax.plot([x + 0.38, x - 0.08], [y0 + 2.6, y0 + 1.0], color=color, lw=0.14 * pt)
    if dotted:
        ax.add_patch(Ellipse((x + 0.95, y0 + 2.5), 0.32, 0.32, color=color, lw=0))


# Staves: lines, clef, key signature, time signature and the horizontal spacing of the measures
for staff in range(n_staves):
    y0 = bases[staff]
    staff_measures = measures[staff * MEASURES_PER_STAFF : (staff + 1) * MEASURES_PER_STAFF]
    for line in range(5):
        ax.plot([staff_left, staff_right], [y0 + line, y0 + line], color=INK, lw=0.06 * pt)
    ax.add_collection(
        LineCollection(
            np.stack([np.column_stack([cx[:-1], cy[:-1]]), np.column_stack([cx[1:], cy[1:]])], axis=1)
            + [staff_left + 0.4, y0],
            linewidths=clef_widths,
            colors=INK,
            capstyle="round",
        )
    )
    ax.add_patch(Ellipse((staff_left + 0.4 + 0.55, y0 - 1.05), 0.55, 0.55, color=INK, lw=0))
    cursor = staff_left + 3.4
    for i, (_, pos) in enumerate(key_sig):
        draw_accidental("sharp" if KEY_FIFTHS > 0 else "flat", cursor + 0.45 + i * 0.95, y0 + pos / 2, INK)
    cursor += len(key_sig) * 0.95 + 0.6
    if staff == 0:
        for number, (bottom, top) in ((BEATS_PER_MEASURE, (2.05, 3.95)), (4, (0.05, 1.95))):
            path = TextPath((0, 0), str(number), size=1, prop={"weight": "bold"})
            box = path.get_extents()
            scale = (top - bottom) / box.height
            placed = path.transformed(
                Affine2D().translate(-box.x0 - box.width / 2, -box.y0).scale(scale).translate(cursor + 0.9, y0 + bottom)
            )
            ax.add_patch(PathPatch(placed, color=INK, lw=0))
        cursor += 2.6
    if staff == 0:
        ax.text(staff_right, y0 + 6.3, ORIGIN, ha="right", va="bottom", fontsize=9, color=INK_SOFT, style="italic")
    if staff_measures:
        ax.text(cursor, y0 + 4.9, f"{staff_measures[0]:g}", ha="left", va="bottom", fontsize=7, color=INK_SOFT)

    # Natural widths grow with the length, but slower than in proportion, then fill the staff
    staff_events = [e for e in events if e["measure"] in staff_measures]
    for e in staff_events:
        e["width"] = 1.5 + 1.6 * max(e["dur"], 0.25) ** 0.55 + (1.1 if e["sign"] else 0) + (0.4 if e["dotted"] else 0)
    natural = {m: 0.9 + sum(e["width"] for e in staff_events if e["measure"] == m) for m in staff_measures}
    stretch = (staff_right - cursor) / max(sum(natural.values()), 1e-9) if staff_measures else 1.0
    for m_index, m in enumerate(staff_measures):
        x = cursor + 0.9 * stretch
        for e in (e for e in staff_events if e["measure"] == m):
            e["staff"] = staff
            e["x"] = x + (1.1 if e["sign"] else 0) + 0.7
            x += e["width"] * stretch
        cursor += natural[m] * stretch
        last_piece = staff == n_staves - 1 and m_index == len(staff_measures) - 1
        if last_piece:
            ax.plot([cursor - 0.75, cursor - 0.75], [y0, y0 + 4], color=INK, lw=0.09 * pt)
            ax.add_patch(Rectangle((cursor - 0.45, y0), 0.45, 4, color=INK, lw=0))
        else:
            ax.plot([cursor, cursor], [y0, y0 + 4], color=INK, lw=0.09 * pt)

# Beams: two eighths in one quarter beat, at the whole beat and the half beat after it
for e in events:
    e["beam"] = None
for first, second in zip(events, events[1:], strict=False):
    pair = (first, second)
    if (
        all(not e["rest"] and e["base"] == EIGHTH and not e["dotted"] for e in pair)
        and first["measure"] == second["measure"]
        and first["beat"] % QUARTER == 0
        and abs(second["beat"] - first["beat"] - EIGHTH) < 1e-9
        and first["beam"] is None
    ):
        far = [p["pos"] - 4 for p in pair]
        up = max(far, key=abs) < 0 if abs(far[0]) != abs(far[1]) else far[0] < 0 and far[1] < 0
        first["beam"] = second["beam"] = (pair, up)

# Notes and rests
for e in events:
    if e.get("x") is None:
        continue
    y0, x, color = bases[e["staff"]], e["x"], e["color"]
    if e["rest"]:
        draw_rest(e["base"], x, y0, color, e["dotted"])
        continue
    y = y0 + e["pos"] / 2
    for ledger in [*range(-2, e["pos"] - 1, -2), *range(10, e["pos"] + 1, 2)]:
        ax.plot([x - 0.95, x + 0.95], [y0 + ledger / 2] * 2, color=INK, lw=0.09 * pt)
    hollow = e["base"] >= HALF
    ax.add_patch(
        Ellipse(
            (x, y),
            1.3,
            0.88,
            angle=20,
            facecolor=PAGE_BG if hollow else color,
            edgecolor=color,
            lw=0.16 * pt if hollow else 0,
            zorder=3,
        )
    )
    if e["sign"]:
        draw_accidental(e["sign"], x - 1.2, y, color)
    if e["dotted"]:
        ax.add_patch(Ellipse((x + 1.0, y + (0.5 if e["pos"] % 2 == 0 else 0)), 0.3, 0.3, color=color, lw=0))
    if e["base"] >= WHOLE:
        continue
    if e["beam"]:
        pair, up = e["beam"]
        if e is not pair[0]:
            continue
        sx = [p["x"] + (0.6 if up else -0.6) for p in pair]
        heads = [y0 + p["pos"] / 2 for p in pair]
        ends = [h + (3.5 if up else -3.5) for h in heads]
        slope = np.clip((ends[1] - ends[0]) / (sx[1] - sx[0]), -0.25, 0.25)
        pick = max if up else min
        start = pick(end - slope * (s - sx[0]) for end, s in zip(ends, sx, strict=True))
        beam_y = [start + slope * (s - sx[0]) for s in sx]
        for p, s, h, b in zip(pair, sx, heads, beam_y, strict=True):
            ax.plot([s, s], [h + (0.15 if up else -0.15), b], color=p["color"], lw=0.1 * pt)
        inner = -0.5 if up else 0.5
        ax.add_patch(
            Polygon(
                [(sx[0], beam_y[0]), (sx[1], beam_y[1]), (sx[1], beam_y[1] + inner), (sx[0], beam_y[0] + inner)],
                color=color,
                lw=0,
            )
        )
        continue
    up = e["pos"] < 4
    sx = x + (0.6 if up else -0.6)
    tip = y + (3.5 if up else -3.5)
    ax.plot([sx, sx], [y + (0.15 if up else -0.15), tip], color=color, lw=0.1 * pt)
    if e["base"] == EIGHTH:
        side = -1 if up else 1
        t = np.linspace(0, 1, 40)
        fx = sx + 3 * (1 - t) ** 2 * t * 0.15 + 3 * (1 - t) * t**2 * 1.05 + t**3 * 0.75
        fy = tip + side * (3 * (1 - t) ** 2 * t * 0.9 + 3 * (1 - t) * t**2 * 1.2 + t**3 * 2.5)
        ax.plot(fx, fy, color=color, lw=0.2 * pt, solid_capstyle="round")

# Note names for learners, one row under each staff
for staff in range(n_staves):
    named = [e for e in events if e.get("staff") == staff and not e["rest"]]
    if not named:
        continue
    lowest = min(e["pos"] for e in named)
    name_y = bases[staff] + min(-2.0, lowest / 2 - 1.0)
    for e in named:
        ax.text(e["x"], name_y, e["name"], ha="center", va="top", fontsize=8, color=INK_SOFT)

# Title and key
title = f"{TUNE} · sheet-music-melody · python · matplotlib · anyplot.ai"
fig.text(
    0.5,
    1 - 1.5 / world_h,
    title,
    ha="center",
    va="center",
    fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12,
    fontweight="medium",
    color=INK,
)
if any(e["color"] == BRAND for e in events):
    ax.legend(
        handles=[Line2D([], [], ls="", marker="o", markersize=6, color=BRAND, label="Measure repeats the one before")],
        loc="lower left",
        bbox_to_anchor=(staff_left / world_w, (bases[0] + 6.1) / world_h),
        frameon=False,
        fontsize=8,
        labelcolor=INK_SOFT,
        borderaxespad=0,
        handletextpad=0.3,
    )

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
