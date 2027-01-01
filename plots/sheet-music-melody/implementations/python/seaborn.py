""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.path import Path
from scipy.interpolate import splev, splprep


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the notation is ink, position 1 marks the measures that come back
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants: the tune's name, origin, key and meter, then the rules of treble-clef notation
TUNE = "Alle meine Entchen"
ORIGIN = "Traditional, Germany"
KEY = "C major"
TIME_SIGNATURE = (2, 4)  # quarter notes per measure over 4
MEASURES_PER_STAFF = 4
LETTERS = "CDEFGAB"
MAJOR_KEY_FIFTHS = {"Cb": -7, "Gb": -6, "Db": -5, "Ab": -4, "Eb": -3, "Bb": -2, "F": -1, "C": 0}
MAJOR_KEY_FIFTHS |= {"G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7}
SHARP_ORDER = "FCGDAEB"
SHARP_STEPS = [8, 5, 9, 6, 3, 7, 4]  # F5 C5 G5 D5 A4 E5 B4 in the treble clef
FLAT_STEPS = [4, 7, 3, 6, 2, 5, 1]  # B4 E5 A4 D5 G4 C5 F4
SIGNS = {-2: "♭♭", -1: "♭", 0: "♮", 1: "♯", 2: "♯♯"}
FLAT_LIFT = 0.9  # a flat's bowl, not its middle, sits at the note's height
STAFF_LINES = 5
PITCH_PATTERN = r"([A-G])([#b♯♭]*)(-?\d+)"


def staff_step(letter, octave):
    """Half line distances above E4 on the bottom line; accidentals never move a note."""
    return 7 * octave + LETTERS.index(letter) - 30


# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
df = pd.DataFrame(
    {
        MEASURE: [1] * 4 + [2] * 2 + [3] * 4 + [4] + [5] * 4 + [6] + [7] * 4 + [8] * 2 + [9] * 4 + [10],
        BEAT: [1, 1.5, 2, 2.5, 1, 2, 1, 1.5, 2, 2.5, 1, 1, 1.5, 2, 2.5, 1, 1, 1.5, 2, 2.5, 1, 2, 1, 1.5, 2, 2.5, 1],
        PITCH: ["C4", "D4", "E4", "F4", "G4", "G4"]
        + ["A4"] * 4
        + ["G4"]
        + ["A4"] * 4
        + ["G4"]
        + ["F4"] * 4
        + ["E4", "E4"]
        + ["D4"] * 4
        + ["C4"],
        DURATION: [0.5] * 4 + [1, 1] + [0.5] * 4 + [2] + [0.5] * 4 + [2] + [0.5] * 4 + [1, 1] + [0.5] * 4 + [2],
    }
)

# Plot: reads only df and the constants above
notes = df.dropna(subset=[MEASURE, BEAT, DURATION])
notes = notes[notes[DURATION] > 0].sort_values([MEASURE, BEAT], kind="stable").reset_index(drop=True)
found = [re.fullmatch(PITCH_PATTERN, p.strip()) if isinstance(p, str) else None for p in notes[PITCH]]
notes["rest"] = [m is None for m in found]
notes["step"] = [staff_step(m[1], int(m[3])) if m else 4 for m in found]
notes["alter"] = [len(re.findall("[#♯]", m[2])) - len(re.findall("[b♭]", m[2])) if m else 0 for m in found]
notes["letter"] = [m[1] if m else "" for m in found]

# Note values: a dotted note is 1.5 times a plain one
dur = notes[DURATION].to_numpy(dtype=float)
plain = 2.0 ** np.round(np.log2(dur))
dotted = 2.0 ** np.round(np.log2(dur / 1.5))
notes["dotted"] = np.isclose(dur, 1.5 * dotted) & ~np.isclose(dur, plain)
notes["base"] = np.where(notes["dotted"], dotted, plain)
notes["flags"] = np.maximum(0, -np.log2(notes["base"])).astype(int)

# Key signature and the accidentals it leaves to print
tonic = KEY.split()[0]
fifths = MAJOR_KEY_FIFTHS[tonic] - (3 if "minor" in KEY.lower() else 0)
key_alter = dict.fromkeys(LETTERS, 0)
key_alter |= dict.fromkeys(SHARP_ORDER[: max(fifths, 0)], 1)
key_alter |= dict.fromkeys(SHARP_ORDER[::-1][: max(-fifths, 0)], -1)
key_steps = SHARP_STEPS[:fifths] if fifths > 0 else FLAT_STEPS[:-fifths]
key_sign = SIGNS[1] if fifths > 0 else SIGNS[-1]
printed = []
for _, measure in notes.groupby(MEASURE, sort=False):
    held = {}
    for row in measure.itertuples():
        place = (row.letter, row.step)
        current = held.get(place, key_alter.get(row.letter, 0))
        printed.append(SIGNS.get(row.alter, "") if not row.rest and row.alter != current else "")
        held[place] = row.alter
notes["sign"] = printed

# Measures whose notes come back later or earlier in the tune
content = notes.groupby(MEASURE, sort=False).apply(
    lambda m: tuple(zip(m[BEAT], m[PITCH].astype(str), m[DURATION], strict=True)), include_groups=False
)
returning = content.map(content.value_counts()) > 1
notes["color"] = np.where(notes[MEASURE].map(returning), IMPRINT_PALETTE[0], INK)

# Staves: measures shared out evenly, each measure whole on one staff
measure_ids = list(content.index)
n_staves = int(np.ceil(len(measure_ids) / MEASURES_PER_STAFF))
staves = np.array_split(np.array(measure_ids), n_staves)
staff_of = {m: i for i, group in enumerate(staves) for m in group}
notes["staff"] = notes[MEASURE].map(staff_of)

# Vertical layout in half line distances ("steps"): line i of a staff sits at 2 * i
pitched = notes[~notes["rest"]]
high = max(13.0, pitched["step"].max() + 3 if len(pitched) else 0)
low = min(-4.5, pitched["step"].min() - 2.2 if len(pitched) else 0)
staff_pitch = high - low + 5
y_top = high + 2.5
y_bottom = -(n_staves - 1) * staff_pitch + low - 3

# Note head: a tilted ellipse one space high; the hole of a hollow head is a thinner one
t = np.linspace(0, 2 * np.pi, 72)
tilt, hole_tilt = np.radians(22), np.radians(38)
head = np.column_stack(
    [
        1.32 * np.cos(t) * np.cos(tilt) - 0.86 * np.sin(t) * np.sin(tilt),
        1.32 * np.cos(t) * np.sin(tilt) + 0.86 * np.sin(t) * np.cos(tilt),
    ]
)
head /= head[:, 1].max()
hx = head[:, 0].max()
hole = np.column_stack(
    [
        0.95 * np.cos(t) * np.cos(hole_tilt) - 0.36 * np.sin(t) * np.sin(hole_tilt),
        0.95 * np.cos(t) * np.sin(hole_tilt) + 0.36 * np.sin(t) * np.cos(hole_tilt),
    ]
)

# Horizontal room: fixed room for heads and signs, the rest shared by note length (not in proportion)
header = 6.6 + 1.9 * len(key_steps)
head_room, sign_room, dot_room, pad_left, min_scale = 2 * hx + 1.0, 2.4, 1.6, 2.2, 3.0
notes["fixed"] = head_room + np.where(notes["sign"] != "", sign_room, 0) + np.where(notes["dotted"], dot_room, 0)
notes["weight"] = notes[DURATION] ** 0.6
staff_need = notes.groupby("staff")[["fixed", "weight"]].sum()
x_need = (
    header
    + 4.2
    + 1.6
    + (staff_need["fixed"] + min_scale * staff_need["weight"]).max()
    + pad_left * max(map(len, staves))
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0.015, right=0.985, top=0.9, bottom=0.02)
box = ax.get_position()
axes_w, axes_h = box.width * 8, box.height * 4.5
x_span = max((y_top - y_bottom) * axes_w / axes_h, x_need)
y_bottom = y_top - x_span * axes_h / axes_w  # a short tune keeps its size and leaves room below
pps = axes_w * 72 / x_span  # points per step
ax.set_xlim(0, x_span)
ax.set_ylim(y_bottom, y_top)
ax.set_axis_off()

# Horizontal layout: each staff's leftover room shared by note length
staff_left, staff_right = 0.8, x_span - 0.8
x_head, bar_x = np.zeros(len(notes)), {}
for s, group in enumerate(staves):
    start = staff_left + header + (4.2 if s == 0 else 0)
    on_staff = notes["staff"] == s
    flexible = (staff_right - start) - notes.loc[on_staff, "fixed"].sum() - pad_left * len(group)
    scale = flexible / notes.loc[on_staff, "weight"].sum()
    cursor = start
    for m in group:
        cursor += pad_left
        for i in notes.index[notes[MEASURE] == m]:
            pre = sign_room if notes.at[i, "sign"] else 0
            x_head[i] = cursor + pre + hx
            cursor += notes.at[i, "fixed"] + scale * notes.at[i, "weight"]
        bar_x[m] = cursor
notes["x"] = x_head
notes["y"] = notes["step"] - notes["staff"] * staff_pitch
notes["base_y"] = -notes["staff"] * staff_pitch

line_w, stem_w = 0.75, 1.0
for s, group in enumerate(staves):
    base = -s * staff_pitch
    ax.hlines(base + 2 * np.arange(STAFF_LINES), staff_left, staff_right, color=INK, lw=line_w, zorder=1)

    # Treble clef: one smooth curve whose curl circles the G line
    clef_pts = np.array(
        [
            [0.3, 2.0],
            [1.0, 2.9],
            [0.1, 3.7],
            [-1.0, 2.9],
            [-0.9, 1.0],
            [0.6, 0.3],
            [2.0, 1.3],
            [2.1, 3.4],
            [1.0, 4.9],
            [-0.5, 6.4],
            [-1.2, 8.5],
            [-0.5, 10.9],
            [0.4, 11.7],
            [0.9, 10.7],
            [0.4, 8.5],
            [0.5, 4.0],
            [0.8, -0.5],
            [0.8, -2.6],
            [0.0, -3.6],
            [-0.9, -2.9],
        ]
    )
    tck, _ = splprep(clef_pts.T, s=0)
    cx, cy = splev(np.linspace(0, 1, 500), tck)
    clef_x = staff_left + 3.0
    ax.plot(clef_x + cx, base + cy, color=INK, lw=2.1, solid_capstyle="round", zorder=3)
    ax.scatter(clef_x - 0.65, base - 2.75, s=(1.3 * pps) ** 2, color=INK, lw=0, zorder=3)

    # Key signature on every staff, time signature on the first only
    for i, step in enumerate(key_steps):
        ax.text(
            staff_left + 6.6 + 1.9 * i,
            base + step + FLAT_LIFT * (fifths < 0),
            key_sign,
            fontsize=4.8 * pps,
            ha="center",
            va="center",
        )
    if s == 0:
        for value, y in zip(TIME_SIGNATURE, (6, 2), strict=True):
            ax.text(
                staff_left + header + 1.6,
                base + y,
                str(value),
                fontsize=5.4 * pps,
                fontweight="bold",
                family="DejaVu Serif",
                ha="center",
                va="center_baseline",
            )

    # Measure number of the staff's first measure
    ax.text(staff_left, base + 9.2, str(group[0]), fontsize=8, color=INK_SOFT, ha="left", va="bottom")

    # Bar lines: thin between measures and at the staff's end, thin and thick at the piece's end
    ends = [bar_x[m] for m in group]
    ends[-1] = staff_right
    ax.vlines(ends[:-1], base, base + 8, color=INK, lw=stem_w, zorder=2)
    if s < n_staves - 1:
        ax.vlines(staff_right, base, base + 8, color=INK, lw=stem_w, zorder=2)
    else:
        ax.vlines(staff_right - 1.1, base, base + 8, color=INK, lw=stem_w, zorder=2)
        ax.vlines(staff_right - 0.35, base, base + 8, color=INK, lw=4.2, zorder=2)

heads = notes[~notes["rest"]]
sns.scatterplot(
    data=heads,
    x="x",
    y="y",
    hue="color",
    palette={c: c for c in heads["color"].unique()},
    marker=Path(head),
    s=(2 * np.abs(head).max() * pps) ** 2,
    linewidth=0,
    legend=False,
    zorder=4,
    ax=ax,
)
hollow = heads[heads["base"] >= 2]
sns.scatterplot(
    data=hollow,
    x="x",
    y="y",
    color=PAGE_BG,
    marker=Path(hole),
    s=(2 * np.abs(hole).max() * pps) ** 2,
    linewidth=0,
    legend=False,
    zorder=5,
    ax=ax,
)
on_line = hollow[hollow["step"] % 2 == 0]
ax.hlines(on_line["y"], on_line["x"] - hx, on_line["x"] + hx, color=INK, lw=line_w, zorder=6)

# Ledger lines: one per line position between the staff and the note
for row in heads.itertuples():
    ledgers = list(range(-2, int(row.step) - 1, -2)) + list(range(10, int(row.step) + 1, 2))
    ax.hlines(np.array(ledgers) + row.base_y, row.x - hx - 0.75, row.x + hx + 0.75, color=INK, lw=line_w, zorder=2)

# Stems: up on the right below the middle line, down on the left from it
direction = np.where(heads["step"] < 4, 1, -1)
stems = pd.DataFrame(
    {
        "x": heads["x"] + direction * (hx - 0.1),
        "y0": heads["y"] + 0.3 * direction,
        "y1": heads["y"] + 7 * direction,
        "dir": direction,
        "color": heads["color"],
    }
)
stems = stems[heads["base"] < 4]

# Beams: two eighths in one quarter beat share one direction, set by the note farther from the middle line
beamed = set()
eighths = heads[(heads["flags"] == 1) & ~heads["dotted"]]
for i, j in zip(eighths.index[:-1], eighths.index[1:], strict=True):
    first, second = eighths.loc[i], eighths.loc[j]
    pair = (first[MEASURE] == second[MEASURE]) and first[BEAT] % 1 == 0 and second[BEAT] == first[BEAT] + 0.5
    if not pair or j != i + 1:
        continue
    offsets = np.array([first["step"] - 4, second["step"] - 4])
    far = offsets[np.argmax(np.abs(offsets))]
    up = far < 0 and not (abs(offsets[0]) == abs(offsets[1]) and offsets[0] * offsets[1] < 0)
    d = 1 if up else -1
    xs = np.array([first["x"], second["x"]]) + d * (hx - 0.1)
    ys = np.array([first["y"], second["y"]])
    slope = np.clip((ys[1] - ys[0]) / (xs[1] - xs[0]), -0.18, 0.18)
    reach = ys + 7 * d - slope * (xs - xs[0])
    anchor = reach.max() if up else reach.min()
    beam_y = anchor + slope * (xs - xs[0])
    stems.loc[[i, j], ["x", "y0", "y1", "dir"]] = np.column_stack([xs, ys + 0.3 * d, beam_y, [d, d]])
    ax.fill(
        [xs[0], xs[1], xs[1], xs[0]],
        [beam_y[0], beam_y[1], beam_y[1] - 1.0 * d, beam_y[0] - 1.0 * d],
        color=first["color"],
        lw=0,
        zorder=4,
    )
    beamed |= {i, j}
ax.vlines(stems["x"], stems["y0"], stems["y1"], colors=stems["color"], lw=stem_w, zorder=4)

# Flags: on the right of the stem, also on a down stem
bez = np.linspace(0, 1, 30)[:, None]
outer = (
    (1 - bez) ** 3 * [0, 0]
    + 3 * (1 - bez) ** 2 * bez * [0.2, -1.6]
    + 3 * (1 - bez) * bez**2 * [2.0, -1.8]
    + bez**3 * [1.2, -4.6]
)
inner = (
    (1 - bez) ** 3 * [1.2, -4.6]
    + 3 * (1 - bez) ** 2 * bez * [1.5, -2.6]
    + 3 * (1 - bez) * bez**2 * [0.2, -2.2]
    + bez**3 * [0, -1.2]
)
flag = np.vstack([outer, inner])
for i in stems.index.difference(list(beamed)):
    for k in range(int(notes.at[i, "flags"])):
        d = stems.at[i, "dir"]
        ax.fill(
            stems.at[i, "x"] + flag[:, 0],
            stems.at[i, "y1"] + d * (flag[:, 1] - 1.3 * k),
            color=stems.at[i, "color"],
            lw=0,
            zorder=4,
        )

# Dots in a space to the right, accidentals to the left at the head's height
dots = heads[heads["dotted"]]
dot_y = dots["y"] + (dots["step"] % 2 == 0)
ax.scatter(dots["x"] + hx + 0.9, dot_y, s=(0.7 * pps) ** 2, c=dots["color"], lw=0, zorder=4)
for row in heads[heads["sign"] != ""].itertuples():
    ax.text(
        row.x - hx - 0.5,
        row.y + FLAT_LIFT * (SIGNS[-1] in row.sign),
        row.sign,
        fontsize=4.8 * pps,
        color=row.color,
        ha="right",
        va="center",
    )

# Rests in their own signs
zigzag = np.array([[-0.5, 6.6], [0.5, 5.2], [-0.4, 4.2], [0.6, 2.8], [-0.4, 3.1], [0.1, 1.6]])
for row in notes[notes["rest"]].itertuples():
    yb = row.base_y
    if row.base >= 4:
        ax.fill(row.x + np.array([-1.1, 1.1, 1.1, -1.1]), yb + np.array([6, 6, 5, 5]), color=INK, lw=0)
    elif row.base >= 2:
        ax.fill(row.x + np.array([-1.1, 1.1, 1.1, -1.1]), yb + np.array([4, 4, 5, 5]), color=INK, lw=0)
    elif row.base >= 1:
        ax.plot(row.x + zigzag[:, 0], yb + zigzag[:, 1], color=INK, lw=2.4, solid_joinstyle="miter")
    else:
        ax.plot([row.x + 0.8, row.x - 0.3], [yb + 5.6, yb + 1.8], color=INK, lw=stem_w)
        ax.scatter(row.x - 0.3, yb + 5.3, s=(1.2 * pps) ** 2, color=INK, lw=0)
        ax.plot([row.x - 0.3, row.x + 0.8], [yb + 5.0, yb + 5.6], color=INK, lw=stem_w)

# Note names for learners, one row under each staff
name_y = low - 0.6
for row in heads.itertuples():
    sounding = row.letter + {1: "♯", -1: "♭", 2: "♯♯", -2: "♭♭"}.get(row.alter, "")
    ax.text(row.x, row.base_y + name_y, sounding, fontsize=8, color=INK_SOFT, ha="center", va="top")

# Style
title = f"{TUNE} · sheet-music-melody · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK, pad=13)
ax.text(staff_right, high, ORIGIN, fontsize=8, color=INK_SOFT, style="italic", ha="right", va="bottom")
if returning.any():
    key = Line2D([], [], marker=Path(head), ls="none", markersize=9, color=IMPRINT_PALETTE[0])
    ax.legend(
        [key],
        [f"Measures heard twice or more ({int(returning.sum())})"],
        loc="lower center",
        bbox_to_anchor=(0.5, 1.0 - 3.2 / (y_top - y_bottom)),
        fontsize=8,
        frameon=False,
        labelcolor=INK_SOFT,
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
