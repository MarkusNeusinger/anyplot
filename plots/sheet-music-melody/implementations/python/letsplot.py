""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Created: 2027-01-01
"""

import math
import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    ggtitle,
    guide_legend,
    guides,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_size_identity,
    theme,
    theme_void,
)
from scipy.interpolate import splev, splprep


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the notation is printed in ink, a returning measure in the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants: the tune's key and meter, and the rules of treble-clef notation
TUNE = "Frère Jacques"
ORIGIN = "Traditional, France"
KEY_FIFTHS = -1  # F major: one flat (positive numbers count sharps)
BEATS_PER_MEASURE = 4  # 4/4, counted in quarter notes
MEASURES_PER_STAFF = 4
STEP_OF_LETTER = {letter: k for k, letter in enumerate("CDEFGAB")}
EIGHTH = 0.5  # the shortest length drawn, joined in pairs by a beam or given a flag
DOTTED = 1.5  # a dot lengthens a note by half of its plain length
SHARP_ORDER = [("F", 8), ("C", 5), ("G", 9), ("D", 6), ("A", 3), ("E", 7), ("B", 4)]
FLAT_ORDER = [("B", 4), ("E", 7), ("A", 3), ("D", 6), ("G", 2), ("C", 5), ("F", 1)]
SIGN = {"#": "♯", "b": "♭", "": "♮"}
LENGTH_NAMES = {
    4: "whole",
    3: "dotted half",
    2: "half",
    1.5: "dotted quarter",
    1: "quarter",
    0.75: "dotted eighth",
    0.5: "eighth",
}
STAFF_GAP = 14  # vertical distance between the bottom lines of two staves, in line spaces
STEM = 3.5  # stem length in line spaces
FIRST_TIME = "first time"
REPEATED = "repeat of the measure before"


def ellipse(cx, cy, a, b, tilt, n=28):
    """Points of an ellipse with half axes a, b, rotated by tilt degrees."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return cx + a * np.cos(t) * c - b * np.sin(t) * s, cy + a * np.cos(t) * s + b * np.sin(t) * c


# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
phrases = [
    [("F4", 1), ("G4", 1), ("A4", 1), ("F4", 1)],
    [("A4", 1), ("Bb4", 1), ("C5", 2)],
    [("C5", 0.5), ("D5", 0.5), ("C5", 0.5), ("Bb4", 0.5), ("A4", 1), ("F4", 1)],
    [("F4", 1), ("C4", 1), ("F4", 2)],
]
rows = []
for number, notes in enumerate([p for p in phrases for _ in range(2)], start=1):
    beat = 1.0
    for pitch, length in notes:
        rows.append({MEASURE: number, BEAT: beat, PITCH: pitch, DURATION: length})
        beat += length
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
notes = df.dropna(subset=[MEASURE, BEAT, DURATION]).sort_values([MEASURE, BEAT], kind="stable").reset_index(drop=True)
notes[PITCH] = notes[PITCH].astype("string").fillna("").str.strip()
parts = notes[PITCH].str.extract(r"^([A-G])([#b]?)(-?\d+)$")
notes["letter"], notes["acc"] = parts[0], parts[1].fillna("")
notes["octave"] = pd.to_numeric(parts[2], errors="coerce").astype(float)
notes["is_rest"] = notes["letter"].isna()
notes["pos"] = notes["octave"] * 7 + notes["letter"].map(STEP_OF_LETTER) - 30  # half line spaces above E4
notes["y"] = notes["pos"] / 2
notes["length"] = notes[DURATION].map(lambda d: LENGTH_NAMES.get(d, f"{d:g} quarter notes"))
notes["name"] = notes["letter"].fillna("") + notes["acc"].map(lambda a: SIGN.get(a, "") if a else "")

# A measure sung again colors the notes that repeat the measure before
signature = notes.groupby(MEASURE, sort=False).apply(
    lambda m: tuple(zip(m[BEAT], m[PITCH], m[DURATION], strict=True)), include_groups=False
)
repeat_of_previous = signature.eq(signature.shift()) & signature.index.to_series().diff().eq(1)
notes["part"] = notes[MEASURE].map(lambda m: REPEATED if repeat_of_previous.get(m, False) else FIRST_TIME)

# Accidentals: printed only where a note differs from the key signature or an earlier sign in its measure
key_order = SHARP_ORDER if KEY_FIFTHS > 0 else FLAT_ORDER
key_acc = {letter: ("#" if KEY_FIFTHS > 0 else "b") for letter, _ in key_order[: abs(KEY_FIFTHS)]}
printed = []
state = {}
for i, row in notes.iterrows():
    if i == 0 or row[MEASURE] != notes.at[i - 1, MEASURE]:
        state = {}
    if row["is_rest"]:
        printed.append("")
        continue
    current = state.get((row["letter"], row["octave"]), key_acc.get(row["letter"], ""))
    printed.append(SIGN[row["acc"]] if row["acc"] != current else "")
    state[(row["letter"], row["octave"])] = row["acc"]
notes["printed_acc"] = printed

# Horizontal layout: longer notes take more room, each staff is stretched to the same width
notes["lead"] = 0.9 + np.where(notes["printed_acc"] != "", 0.9, 0.0)
notes["slot"] = notes["lead"] + 1.1 + 1.1 * notes[DURATION] ** 0.6
measure_ids = list(dict.fromkeys(notes[MEASURE]))
natural = notes.groupby(MEASURE, sort=False)["slot"].sum() + 0.6
staff_of = {m: k // MEASURES_PER_STAFF for k, m in enumerate(measure_ids)}
n_staves = max(staff_of.values()) + 1
key_width = 0.85 * abs(KEY_FIFTHS)
prefix = [3.3 + key_width + (2.2 if s == 0 else 0.6) for s in range(n_staves)]
content = [natural[[m for m in measure_ids if staff_of[m] == s]].sum() for s in range(n_staves)]
staff_width = max(p + c for p, c in zip(prefix, content, strict=True))
base = {s: (n_staves - 1 - s) * STAFF_GAP for s in range(n_staves)}

x_of, bar_x, measure_start = {}, {}, {}
for s in range(n_staves):
    stretch = (staff_width - prefix[s]) / content[s]
    cursor = prefix[s]
    for m in [m for m in measure_ids if staff_of[m] == s]:
        measure_start[m] = cursor
        cursor += 0.3 * stretch
        for i in notes.index[notes[MEASURE] == m]:
            x_of[i] = cursor + notes.at[i, "lead"] * stretch
            cursor += notes.at[i, "slot"] * stretch
        cursor += 0.3 * stretch
        bar_x[m] = cursor
notes["x"] = notes.index.map(x_of)
notes["staff"] = notes[MEASURE].map(staff_of)
notes["yb"] = notes["y"] + notes["staff"].map(base)

# Stem directions: single notes by their height, beamed eighth pairs by the note farther from the middle line
notes["dir"] = np.where(notes["pos"] < 4, 1, -1)
notes["beam_with"] = -1
for i in notes.index[:-1]:
    j = i + 1
    pair = (
        notes.at[i, DURATION] == EIGHTH
        and notes.at[j, DURATION] == EIGHTH
        and notes.at[i, MEASURE] == notes.at[j, MEASURE]
        and notes.at[i, BEAT] % 1 == 0
        and notes.at[j, BEAT] == notes.at[i, BEAT] + 0.5
        and not notes.at[i, "is_rest"]
        and not notes.at[j, "is_rest"]
        and notes.at[i, "beam_with"] < 0
    )
    if pair:
        d_i, d_j = notes.at[i, "pos"] - 4, notes.at[j, "pos"] - 4
        shared = (
            -1 if abs(d_i) == abs(d_j) and d_i * d_j < 0 else (1 if (d_i if abs(d_i) > abs(d_j) else d_j) < 0 else -1)
        )
        notes.loc[[i, j], "dir"] = shared
        notes.at[i, "beam_with"], notes.at[j, "beam_with"] = j, i

# Glyphs of the notation, collected as rows for the library's polygon, path and segment layers
heads, holes, segs, paths, texts = [], [], [], [], []
pitched = notes[~notes["is_rest"]]
for i, n in pitched.iterrows():
    hx, hy = ellipse(n["x"], n["yb"], 0.64, 0.46, 20)
    info = {
        "part": n["part"],
        "note": n["name"] + f"{n['octave']:.0f}",
        "length": n["length"],
        "m": int(n[MEASURE]),
        "b": f"{n[BEAT]:g}",
    }
    heads += [{"gx": gx, "gy": gy, "g": f"h{i}", **info} for gx, gy in zip(hx, hy, strict=True)]
    if n[DURATION] >= 2:
        ix, iy = ellipse(n["x"], n["yb"], 0.42, 0.2, 35 if n[DURATION] < 4 else -55)
        holes += [{"gx": gx, "gy": gy, "g": f"o{i}"} for gx, gy in zip(ix, iy, strict=True)]
    staff_y = base[n["staff"]]
    for ledger in [*range(-2, int(n["pos"]) - 1, -2), *range(10, int(n["pos"]) + 1, 2)]:
        segs.append(
            {
                "x": n["x"] - 0.95,
                "y": staff_y + ledger / 2,
                "xend": n["x"] + 0.95,
                "yend": staff_y + ledger / 2,
                "part": FIRST_TIME,
                "w": 0.9,
            }
        )
    if n["printed_acc"]:
        texts.append({"x": n["x"] - 1.35, "y": n["yb"], "label": n["printed_acc"], "part": n["part"], "size": 17})
    if n[DURATION] / 2 ** math.floor(math.log2(n[DURATION])) == DOTTED:
        dot_y = n["yb"] + (0.5 if n["pos"] % 2 == 0 else 0)
        dx, dy = ellipse(n["x"] + 1.0, dot_y, 0.16, 0.16, 0, 12)
        heads += [{"gx": gx, "gy": gy, "g": f"d{i}", **info} for gx, gy in zip(dx, dy, strict=True)]
    texts.append({"x": n["x"], "y": staff_y - 3.3, "label": n["name"], "part": "name", "size": 7})

# Stems, beams and flags
for i, n in pitched[pitched[DURATION] < 4].iterrows():
    d = n["dir"]
    sx = n["x"] + (0.58 if d > 0 else -0.58)
    tip_y = n["yb"] + d * STEM
    j = n["beam_with"]
    if j >= 0:
        other = notes.loc[j]
        left, right = (n, other) if i < j else (other, n)
        tips = np.array([left["yb"], right["yb"]]) + d * STEM
        slope = np.clip(tips[1] - tips[0], -0.75, 0.75)
        mid = tips.mean()
        line = np.array([mid - slope / 2, mid + slope / 2])
        shortest = np.min(d * (line - np.array([left["yb"], right["yb"]])))
        line = line + d * max(0.0, 2.8 - shortest)
        tip_y = line[0] if i < j else line[1]
        if i < j:
            lx, rx = left["x"] + 0.58 * d, right["x"] + 0.58 * d
            thick = -d * 0.5
            paths += [
                {"px": px, "py": py, "g": f"b{i}", "part": n["part"], "line": False}
                for px, py in [(lx, line[0]), (rx, line[1]), (rx, line[1] + thick), (lx, line[0] + thick)]
            ]
    elif n[DURATION] < 2 * EIGHTH:
        flag = np.array([[0, 0], [0.2, -0.55], [0.75, -1.15], [0.85, -1.9], [0.6, -2.6]])
        paths += [
            {"px": sx + fx, "py": tip_y + fy * d, "g": f"f{i}", "part": n["part"], "line": True} for fx, fy in flag
        ]
    segs.append({"x": sx, "y": n["yb"] + d * 0.15, "xend": sx, "yend": tip_y, "part": n["part"], "w": 0.9})

# Rests, drawn as their own signs in the middle of the staff
rests = []
for i, n in notes[notes["is_rest"]].iterrows():
    mid = base[n["staff"]] + 2
    if n[DURATION] >= 2:
        top = mid + 1.0 if n[DURATION] >= 4 else mid + 0.45
        shape = [(-0.55, top - 0.45), (0.55, top - 0.45), (0.55, top), (-0.55, top)]
    elif n[DURATION] >= 1:
        shape = [(-0.15, 1.5), (0.35, 0.75), (-0.05, 0.15), (0.3, -0.5), (-0.2, -0.3), (-0.25, -0.75)]
    else:
        shape = [(-0.35, 0.55), (0.0, 0.4), (0.35, 0.6), (-0.1, -0.9)]
    closed = n[DURATION] >= 2
    rests += [
        {
            "px": n["x"] + sx,
            "py": (sy if closed else mid + sy),
            "g": f"r{i}",
            "closed": closed,
            "length": n["length"],
            "m": int(n[MEASURE]),
            "b": f"{n[BEAT]:g}",
        }
        for sx, sy in shape
    ]

# Staff lines, bar lines, the final double bar
for s in range(n_staves):
    for line_k in range(5):
        segs.append(
            {
                "x": 0.2,
                "y": base[s] + line_k,
                "xend": staff_width,
                "yend": base[s] + line_k,
                "part": FIRST_TIME,
                "w": 0.45,
            }
        )
for m in measure_ids:
    y0 = base[staff_of[m]]
    final = m == measure_ids[-1]
    segs.append(
        {
            "x": bar_x[m] - (0.45 if final else 0),
            "y": y0,
            "xend": bar_x[m] - (0.45 if final else 0),
            "yend": y0 + 4,
            "part": FIRST_TIME,
            "w": 0.9,
        }
    )
    if final:
        segs.append(
            {"x": bar_x[m] - 0.12, "y": y0, "xend": bar_x[m] - 0.12, "yend": y0 + 4, "part": FIRST_TIME, "w": 3.2}
        )

# Treble clef: one smooth curve whose curl circles the G line, key signature on every staff, meter on the first
turn = np.linspace(0.5 * np.pi, 4.15 * np.pi, 40)
grow = (turn - turn[0]) / (turn[-1] - turn[0])
curl = np.column_stack([-(0.18 + 0.72 * grow) * np.cos(turn), 1.05 + (0.28 + 0.92 * grow) * np.sin(turn)])
upper = np.array(
    [
        [0.95, 2.6],
        [0.55, 3.6],
        [0.2, 4.5],
        [0.25, 5.4],
        [0.55, 5.9],
        [0.75, 5.35],
        [0.45, 4.6],
        [0.1, 3.7],
        [0.05, 2.3],
        [0.15, 0.6],
        [0.3, -0.9],
        [0.1, -1.45],
        [-0.35, -1.4],
        [-0.45, -1.0],
    ]
)
control = np.vstack([curl, upper])
spline, _ = splprep(control.T, s=0.02)
clef_x, clef_y = splev(np.linspace(0, 1, 260), spline)
for s in range(n_staves):
    paths += [
        {"px": 1.55 + cx, "py": base[s] + cy, "g": f"c{s}", "part": FIRST_TIME, "line": True}
        for cx, cy in zip(clef_x, clef_y, strict=True)
    ]
    for k, (_, key_pos) in enumerate(key_order[: abs(KEY_FIFTHS)]):
        texts.append(
            {
                "x": 3.6 + 0.85 * k,
                "y": base[s] + key_pos / 2 + (0.28 if KEY_FIFTHS < 0 else 0),
                "label": "♯" if KEY_FIFTHS > 0 else "♭",
                "part": FIRST_TIME,
                "size": 17,
            }
        )
    texts.append(
        {
            "x": measure_start[[m for m in measure_ids if staff_of[m] == s][0]] + 0.2,
            "y": base[s] + 5.2,
            "label": str(int([m for m in measure_ids if staff_of[m] == s][0])),
            "part": "name",
            "size": 6,
        }
    )
for half in (3, 1):
    texts.append(
        {
            "x": 3.6 + key_width + 1.0,
            "y": base[0] + half,
            "label": str(BEATS_PER_MEASURE),
            "part": FIRST_TIME,
            "size": 18,
        }
    )

path_df = pd.DataFrame(paths)
shape_df = path_df[~path_df["line"]]
line_df = path_df[path_df["line"]]
seg_df = pd.DataFrame(segs)
text_df = pd.DataFrame(texts)
ink_of = {FIRST_TIME: INK, REPEATED: BRAND, "name": INK_SOFT}
y_low = -4.5
y_high = base[0] + 7.4
x_low, x_high = -0.2, staff_width + 0.4

note_tips = layer_tooltips().title("@note").line("length|@length").line("measure|@m").line("beat|@b")
plot = (
    ggplot()
    + geom_segment(aes("x", "y", xend="xend", yend="yend", color="part", size="w"), data=seg_df, tooltips="none")
    + geom_polygon(aes("px", "py", group="g", fill="part"), data=shape_df, size=0, tooltips="none")
    + geom_path(aes("px", "py", group="g", color="part"), data=line_df, size=1.5, tooltips="none")
    + geom_text(aes("x", "y", label="label", color="part", size="size"), data=text_df, family="serif", tooltips="none")
    + geom_text(
        x=staff_width, y=base[0] + 6.6, label=ORIGIN, hjust=1, color=INK_SOFT, size=7, family="serif", fontface="italic"
    )
)
if heads:
    plot += geom_polygon(aes("gx", "gy", group="g", fill="part"), data=pd.DataFrame(heads), size=0, tooltips=note_tips)
if holes:
    plot += geom_polygon(aes("gx", "gy", group="g"), data=pd.DataFrame(holes), fill=PAGE_BG, size=0, tooltips="none")
if rests:
    rest_df = pd.DataFrame(rests)
    rest_tips = layer_tooltips().title("rest").line("length|@length").line("measure|@m").line("beat|@b")
    plot += geom_polygon(
        aes("px", "py", group="g"), data=rest_df[rest_df["closed"]], fill=INK, size=0, tooltips=rest_tips
    )
    plot += geom_path(
        aes("px", "py", group="g"), data=rest_df[~rest_df["closed"]], color=INK, size=2.2, tooltips=rest_tips
    )

title = f"{TUNE} · sheet-music-melody · python · letsplot · anyplot.ai"
plot = (
    plot
    + scale_fill_manual(values=ink_of, breaks=[FIRST_TIME, REPEATED], name=MEASURE)
    + scale_color_manual(values=ink_of, guide="none")
    + guides(fill=guide_legend(nrow=1) if repeat_of_previous.any() else "none")
    + coord_fixed(ratio=1, xlim=[x_low, x_high], ylim=[y_low, y_high])
    + ggtitle(title)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(color=INK, size=round(16 * min(1.0, 67 / len(title)))),
        legend_position="bottom",
        legend_background=element_blank(),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=10),
    )
    + scale_size_identity()
)

# Save
canvas = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))
ggsave(canvas, f"plot-{THEME}.png", scale=4, path=".")
ggsave(canvas, f"plot-{THEME}.html", path=".")
