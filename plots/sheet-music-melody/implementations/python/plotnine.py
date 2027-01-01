""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 89/100 | Created: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_identity,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from scipy.interpolate import splev, splprep


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — marks the returning phrase

# Constants: the piece's key, metre and credits, set together with the table
TUNE = "Minuet in G"
COMPOSER = "Christian Petzold, 1725"
KEY_FIFTHS = 1  # sharps (positive) or flats (negative) of the key: G major has one sharp
TIME_SIGNATURE = (3, 4)  # quarter notes per measure over the quarter-note unit
MEASURES_PER_STAFF = 4
STAFF_PITCH = 10.5  # distance between the bottom lines of two staves, in staff spaces
LETTERS = "CDEFGAB"
SHARP_ORDER = [("F", 5), ("C", 5), ("G", 5), ("D", 5), ("A", 4), ("E", 5), ("B", 4)]
FLAT_ORDER = [("B", 4), ("E", 5), ("A", 4), ("D", 5), ("G", 4), ("C", 5), ("F", 4)]
HEAD_RX, HEAD_RY, HEAD_TILT = 0.62, 0.45, np.radians(20)
STEM_LENGTH = 3.5
STAFF_LINES = 5
EIGHTHS_PER_BEAM = 2  # a beam joins the two eighth notes of one quarter beat


def steps_from_e4(letter, octave):
    """Half line distances above the bottom staff line (E4)."""
    return octave * 7 + LETTERS.index(letter) - (4 * 7 + 2)


def ellipse(x, y, rx, ry, tilt):
    t = np.linspace(0, 2 * np.pi, 40)
    return x + rx * np.cos(t) * np.cos(tilt) - ry * np.sin(t) * np.sin(tilt), y + rx * np.cos(t) * np.sin(
        tilt
    ) + ry * np.sin(t) * np.cos(tilt)


def accidental_strokes(alter, x, y):
    """Segments (x, y, xend, yend, width) of a sharp (+1), flat (-1) or natural (0) centred at y."""
    if alter > 0:
        return [
            (x - 0.2, y - 1.3, x - 0.2, y + 1.15, 1.0),
            (x + 0.2, y - 1.15, x + 0.2, y + 1.3, 1.0),
            (x - 0.5, y + 0.22, x + 0.5, y + 0.52, 1.8),
            (x - 0.5, y - 0.52, x + 0.5, y - 0.22, 1.8),
        ]
    if alter < 0:
        return [
            (x - 0.25, y - 0.45, x - 0.25, y + 1.9, 1.0),
            (x - 0.25, y - 0.45, x + 0.3, y + 0.15, 2.4),
            (x + 0.3, y + 0.15, x + 0.15, y + 0.5, 2.0),
            (x + 0.15, y + 0.5, x - 0.25, y + 0.25, 1.6),
        ]
    return [
        (x - 0.2, y - 0.45, x - 0.2, y + 1.3, 1.0),
        (x + 0.2, y - 1.3, x + 0.2, y + 0.45, 1.0),
        (x - 0.2, y + 0.2, x + 0.2, y + 0.42, 2.4),
        (x - 0.2, y - 0.42, x + 0.2, y - 0.2, 2.4),
    ]


# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
# Minuet in G major, BWV Anh. 114, from the Notebook for Anna Magdalena Bach (1725), right hand
minuet = [
    [("D5", 1), ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5)],
    [("D5", 1), ("G4", 1), ("G4", 1)],
    [("E5", 1), ("C5", 0.5), ("D5", 0.5), ("E5", 0.5), ("F#5", 0.5)],
    [("G5", 1), ("G4", 1), ("G4", 1)],
    [("C5", 1), ("D5", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5)],
    [("B4", 1), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("G4", 0.5)],
    [("F#4", 1), ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("G4", 0.5)],
    [("A4", 3)],
    [("D5", 1), ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5)],
    [("D5", 1), ("G4", 1), ("G4", 1)],
    [("E5", 1), ("C5", 0.5), ("D5", 0.5), ("E5", 0.5), ("F#5", 0.5)],
    [("G5", 1), ("G4", 1), ("G4", 1)],
    [("C5", 1), ("D5", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5)],
    [("B4", 1), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("G4", 0.5)],
    [("A4", 1), ("B4", 0.5), ("A4", 0.5), ("G4", 0.5), ("F#4", 0.5)],
    [("G4", 3)],
]
rows = []
for number, notes in enumerate(minuet, start=1):
    starts = 1 + np.cumsum([0] + [length for _, length in notes[:-1]])
    rows += [(number, start, pitch, length) for start, (pitch, length) in zip(starts, notes, strict=True)]
df = pd.DataFrame(rows, columns=[MEASURE, BEAT, PITCH, DURATION])

# Plot: reads only df and the constants above
notes = df.dropna(subset=[MEASURE, BEAT, DURATION]).sort_values([MEASURE, BEAT], kind="stable").reset_index(drop=True)
notes["measure_id"] = notes[MEASURE].astype(int)
parsed = notes[PITCH].astype("string").fillna("").str.extract(r"^\s*([A-Ga-g])([#b♯♭]?)(-?\d)\s*$")
notes["is_rest"] = parsed[0].isna()
notes["letter"] = parsed[0].str.upper()
notes["alter"] = parsed[1].map({"#": 1, "♯": 1, "b": -1, "♭": -1}).fillna(0).astype(int)
notes["octave"] = pd.to_numeric(parsed[2])
notes["steps"] = [
    np.nan if rest else steps_from_e4(letter, int(octave))
    for rest, letter, octave in zip(notes["is_rest"], notes["letter"], notes["octave"], strict=True)
]
dur = notes[DURATION].astype(float)
notes["base"] = 2.0 ** np.floor(np.log2(dur.clip(lower=1 / 64)))
notes["dotted"] = np.isclose(dur, notes["base"] * 1.5)
notes["hollow"] = notes["base"] >= 2
notes["stemmed"] = notes["base"] < 4
notes["eighth"] = notes["base"] <= 0.5

# Key signature and the accidentals each measure has to print
key_letters = SHARP_ORDER[: max(KEY_FIFTHS, 0)] + FLAT_ORDER[: max(-KEY_FIFTHS, 0)]
key_alter = {letter: int(np.sign(KEY_FIFTHS)) for letter, _ in key_letters}
printed = []
state = {}
previous_measure = None
for measure, rest, letter, octave, alter in notes[["measure_id", "is_rest", "letter", "octave", "alter"]].itertuples(
    index=False
):
    if measure != previous_measure:
        state, previous_measure = {}, measure
    if rest:
        printed.append(None)
        continue
    current = state.get((letter, octave), key_alter.get(letter, 0))
    printed.append(None if alter == current else alter)
    state[(letter, octave)] = alter
notes["printed_alter"] = printed

# Returning phrase: runs of two or more measures repeating earlier measures note for note
signature = notes.groupby("measure_id", sort=False).apply(
    lambda m: tuple(zip(m[BEAT], m[PITCH].astype("string").fillna(""), m[DURATION], strict=True)), include_groups=False
)
first_seen, match = {}, {}
for measure, sig in signature.items():
    if sig in first_seen:
        match[measure] = first_seen[sig]
    else:
        first_seen[sig] = measure
runs = []
for measure in signature.index:
    if measure in match:
        if runs and runs[-1][-1][0] == measure - 1 and runs[-1][-1][1] == match[measure] - 1:
            runs[-1].append((measure, match[measure]))
        else:
            runs.append([(measure, match[measure])])
runs = [run for run in runs if len(run) >= 2]
returning = {measure for run in runs for measure, _ in run}
notes["color"] = np.where(notes["measure_id"].isin(returning), BRAND, INK)

# Horizontal layout: spacing grows with length but less than in proportion
notes["slot"] = 1.5 * (1 + notes[DURATION].astype(float).clip(lower=0.25)) ** 0.6 + np.where(
    notes["printed_alter"].notna(), 1.0, 0.0
)
measure_ids = list(dict.fromkeys(notes["measure_id"]))
staff_of = {measure: i // MEASURES_PER_STAFF for i, measure in enumerate(measure_ids)}
n_staves = max(staff_of.values()) + 1
clef_width, key_width = 2.6, 1.05 * len(key_letters) + 0.8
time_width = 3.2
lead = 1.0
natural = notes.groupby("measure_id", sort=False)["slot"].sum() + lead
total_height = (n_staves - 1) * STAFF_PITCH + 12.0
staff_width = total_height * 1.93 - 2.0

positions, measure_bounds = {}, {}
for staff in range(n_staves):
    members = [m for m in measure_ids if staff_of[m] == staff]
    header = clef_width + key_width + (time_width if staff == 0 else 0.4)
    scale = (staff_width - header) / natural[members].sum()
    x = header
    for measure in members:
        measure_bounds[measure] = (x, x + natural[measure] * scale)
        cursor = x + lead * scale
        for idx in notes.index[notes["measure_id"] == measure]:
            offset = 1.0 if pd.notna(notes.at[idx, "printed_alter"]) else 0.0
            positions[idx] = cursor + offset * scale + 0.35
            cursor += notes.at[idx, "slot"] * scale
        x = measure_bounds[measure][1]

notes["x"] = notes.index.map(positions)
notes["staff"] = notes["measure_id"].map(staff_of)
notes["base_y"] = -notes["staff"] * STAFF_PITCH
notes["y"] = notes["base_y"] + notes["steps"] * 0.5

# Stems: single notes below the middle line point up on the right, the others down on the left
notes["up"] = notes["steps"] < 4
notes["beam_group"] = -1
eighths = notes[notes["eighth"] & ~notes["is_rest"] & np.isclose(notes[DURATION], 0.5)]
for (_, quarter), group in eighths.groupby(["measure_id", np.floor(eighths[BEAT])]):
    if (
        len(group) == EIGHTHS_PER_BEAM
        and np.isclose(group[BEAT].iloc[0], quarter)
        and np.isclose(group[BEAT].iloc[1], quarter + 0.5)
    ):
        far = (group["steps"] - 4).to_numpy()
        tie = far.max() > 0 > far.min() and far.max() == -far.min()
        notes.loc[group.index, "up"] = not tie and far[np.argmax(np.abs(far))] < 0
        notes.loc[group.index, "beam_group"] = group.index[0]

head_dx = HEAD_RX * np.cos(HEAD_TILT) - 0.04
notes["stem_x"] = np.where(notes["up"], notes["x"] + head_dx, notes["x"] - head_dx)
notes["stem_end"] = np.where(notes["up"], notes["y"] + STEM_LENGTH, notes["y"] - STEM_LENGTH)

beams = []
for group_id, group in notes[notes["beam_group"] >= 0].groupby("beam_group"):
    x0, x1 = group["stem_x"].iloc[0], group["stem_x"].iloc[-1]
    slope = np.clip(0.5 * (group["y"].iloc[-1] - group["y"].iloc[0]) / (x1 - x0), -0.25, 0.25)
    line = slope * (group["stem_x"] - x0)
    up = bool(group["up"].iloc[0])
    shift = (group["y"] - line).max() + STEM_LENGTH if up else (group["y"] - line).min() - STEM_LENGTH
    notes.loc[group.index, "stem_end"] = shift + line
    thickness = -0.5 if up else 0.5
    beams.append(
        pd.DataFrame(
            {
                "x": [x0 - 0.06, x1 + 0.06, x1 + 0.06, x0 - 0.06],
                "y": [
                    shift - 0.06 * slope,
                    shift + line.iloc[-1],
                    shift + line.iloc[-1] + thickness,
                    shift + thickness,
                ],
                "group": group_id,
                "color": group["color"].iloc[0],
            }
        )
    )

# Drawing primitives in staff-space units
thin, stems, heads, paths, texts, dots = [], [], [], [], [], []
ledger = []
for staff in range(n_staves):
    base = -staff * STAFF_PITCH
    thin += [(0, base + line, staff_width, base + line, INK) for line in range(STAFF_LINES)]

    # Treble clef: one smooth curve whose curl circles the G line
    clef = np.array(
        [
            [0.55, 1.15],
            [0.95, 1.55],
            [1.3, 1.05],
            [1.1, 0.25],
            [0.45, -0.05],
            [-0.15, 0.55],
            [-0.15, 1.7],
            [0.45, 2.6],
            [1.15, 3.5],
            [1.4, 4.6],
            [1.2, 5.55],
            [0.85, 5.75],
            [0.6, 5.2],
            [0.62, 4.2],
            [0.78, 2.6],
            [0.92, 0.6],
            [1.0, -0.9],
            [0.75, -1.55],
            [0.25, -1.5],
            [0.15, -1.0],
        ]
    )
    tck, _ = splprep([clef[:, 0], clef[:, 1]], s=0.02, k=3)
    cx, cy = splev(np.linspace(0, 1, 300), tck)
    paths.append(pd.DataFrame({"x": cx + 0.3, "y": cy + base, "group": f"clef{staff}", "color": INK}))
    dots.append((0.58, base - 1.05, INK, 3.2))

    # Key signature at its usual places
    for i, (letter, octave) in enumerate(key_letters):
        kx = clef_width + 0.6 + 1.05 * i
        ky = base + steps_from_e4(letter, octave) * 0.5
        stems += [(sx, sy, ex, ey, w, INK) for sx, sy, ex, ey, w in accidental_strokes(KEY_FIFTHS, kx, ky)]

    # Measure number above the start of the staff
    first_measure = min(m for m in measure_ids if staff_of[m] == staff)
    texts.append((0.2, base + 7.0, str(first_measure), INK_SOFT, 7, "left", "normal"))

# Time signature on the first staff only, two numbers stacked inside the staff
time_x = clef_width + key_width + 1.3
texts.append((time_x, 3.0, str(TIME_SIGNATURE[0]), INK, 22, "center", "bold"))
texts.append((time_x, 1.0, str(TIME_SIGNATURE[1]), INK, 22, "center", "bold"))

# Bar lines: thin between measures, thin and thick at the end of the piece
bars_thick = []
for measure, (_, end) in measure_bounds.items():
    base = -staff_of[measure] * STAFF_PITCH
    if measure == measure_ids[-1]:
        thin.append((end - 0.95, base, end - 0.95, base + 4, INK))
        bars_thick.append((end - 0.15, base, end - 0.15, base + 4, INK))
    else:
        thin.append((end, base, end, base + 4, INK))

for row in notes.itertuples():
    color = row.color
    if row.is_rest:
        mid = row.base_y + 2
        if row.base >= 4:
            heads.append(
                pd.DataFrame(
                    {
                        "x": [row.x - 0.6, row.x + 0.6, row.x + 0.6, row.x - 0.6],
                        "y": [mid + 1, mid + 1, mid + 0.5, mid + 0.5],
                        "group": f"r{row.Index}",
                        "fill": color,
                        "color": color,
                    }
                )
            )
        elif row.base >= 2:
            heads.append(
                pd.DataFrame(
                    {
                        "x": [row.x - 0.6, row.x + 0.6, row.x + 0.6, row.x - 0.6],
                        "y": [mid, mid, mid + 0.5, mid + 0.5],
                        "group": f"r{row.Index}",
                        "fill": color,
                        "color": color,
                    }
                )
            )
        elif row.base >= 1:
            zig = np.array([[-0.25, 1.5], [0.3, 0.8], [-0.2, 0.2], [0.3, -0.5], [-0.2, -0.35], [0.05, -1.3]])
            paths.append(
                pd.DataFrame({"x": row.x + zig[:, 0], "y": mid + zig[:, 1], "group": f"r{row.Index}", "color": color})
            )
        else:
            paths.append(
                pd.DataFrame(
                    {
                        "x": row.x + np.array([-0.3, 0.1, 0.4, -0.05]),
                        "y": mid + np.array([0.55, 0.45, 0.8, -1.0]),
                        "group": f"r{row.Index}",
                        "color": color,
                    }
                )
            )
            dots.append((row.x - 0.28, mid + 0.6, color, 3.4))
        if row.dotted:
            dots.append((row.x + 0.9, mid + 0.5, color, 2.2))
        continue

    # Ledger lines, one per line position between the staff and the note
    for step in list(range(-2, int(row.steps) - 1, -2)) + list(range(10, int(row.steps) + 1, 2)):
        ledger.append((row.x - 0.95, row.base_y + step * 0.5, row.x + 0.95, row.base_y + step * 0.5, color))

    hx, hy = ellipse(row.x, row.y, HEAD_RX, HEAD_RY, HEAD_TILT)
    if row.hollow:
        heads.append(pd.DataFrame({"x": hx, "y": hy, "group": f"h{row.Index}", "fill": color, "color": color}))
        ix, iy = ellipse(row.x, row.y, HEAD_RX * 0.8, HEAD_RY * 0.52, np.radians(35))
        heads.append(pd.DataFrame({"x": ix, "y": iy, "group": f"i{row.Index}", "fill": PAGE_BG, "color": PAGE_BG}))
    else:
        heads.append(pd.DataFrame({"x": hx, "y": hy, "group": f"h{row.Index}", "fill": color, "color": color}))

    if row.stemmed:
        stems.append((row.stem_x, row.y + (0.15 if row.up else -0.15), row.stem_x, row.stem_end, 1.0, color))
    if row.eighth and row.beam_group < 0:
        sign = -1 if row.up else 1
        flag = np.array([[0, 0], [0.15, 0.55], [0.7, 1.15], [0.95, 1.9], [0.7, 2.6]])
        paths.append(
            pd.DataFrame(
                {
                    "x": row.stem_x + flag[:, 0],
                    "y": row.stem_end + sign * flag[:, 1],
                    "group": f"f{row.Index}",
                    "color": color,
                }
            )
        )
    if row.dotted:
        dot_y = row.y + (0.5 if int(row.steps) % 2 == 0 else 0)
        dots.append((row.x + 1.0, dot_y, color, 2.2))
    if pd.notna(row.printed_alter):
        stems += [
            (sx, sy, ex, ey, w, color)
            for sx, sy, ex, ey, w in accidental_strokes(row.printed_alter, row.x - 1.35, row.y)
        ]

# Credits and the key to the colour
texts.append((staff_width, 7.0, COMPOSER, INK_SOFT, 8, "right", "normal"))
bottom = -(n_staves - 1) * STAFF_PITCH
if runs:
    phrase = "; ".join(f"measures {r[0][0]}–{r[-1][0]} repeat measures {r[0][1]}–{r[-1][1]}" for r in runs)
    kx, ky = ellipse(0.6, bottom - 3.2, HEAD_RX, HEAD_RY, HEAD_TILT)
    heads.append(pd.DataFrame({"x": kx, "y": ky, "group": "key", "fill": BRAND, "color": BRAND}))
    texts.append((1.6, bottom - 3.2, f"Returning phrase: {phrase} note for note", INK_SOFT, 8, "left", "normal"))

segments_thin = pd.DataFrame(thin, columns=["x", "y", "xend", "yend", "color"])
segments_ledger = pd.DataFrame(ledger, columns=["x", "y", "xend", "yend", "color"])
segments_thick = pd.DataFrame(bars_thick, columns=["x", "y", "xend", "yend", "color"])
segments_stem = pd.DataFrame(stems, columns=["x", "y", "xend", "yend", "width", "color"])
labels = pd.DataFrame(texts, columns=["x", "y", "label", "color", "size", "ha", "weight"])
dot_frame = pd.DataFrame(dots, columns=["x", "y", "color", "size"])
polygons = pd.concat(heads, ignore_index=True)
path_frame = pd.concat(paths, ignore_index=True)
beam_frame = pd.concat(beams, ignore_index=True) if beams else pd.DataFrame(columns=["x", "y", "group", "color"])

title = f"{TUNE} · sheet-music-melody · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * (67 / len(title) if len(title) > 67 else 1.0)))

plot = (
    ggplot()
    + geom_segment(segments_thin, aes(x="x", y="y", xend="xend", yend="yend", color="color"), size=0.45)
    + geom_segment(segments_ledger, aes(x="x", y="y", xend="xend", yend="yend", color="color"), size=0.55)
    + geom_segment(segments_thick, aes(x="x", y="y", xend="xend", yend="yend", color="color"), size=2.6)
    + geom_segment(
        segments_stem, aes(x="x", y="y", xend="xend", yend="yend", color="color", size="width"), lineend="butt"
    )
    + geom_path(path_frame, aes(x="x", y="y", group="group", color="color"), size=1.5, lineend="round")
    + geom_polygon(polygons, aes(x="x", y="y", group="group", fill="fill", color="color"), size=0.2)
    + geom_polygon(beam_frame, aes(x="x", y="y", group="group", fill="color", color="color"), size=0.2)
    + geom_point(dot_frame, aes(x="x", y="y", color="color", size="size"), stroke=0)
    + geom_text(
        labels[labels["size"] > 10],
        aes(x="x", y="y", label="label", color="color"),
        size=20,
        fontweight="bold",
        family="DejaVu Serif",
    )
    + geom_text(labels[labels["size"] <= 10], aes(x="x", y="y", label="label", color="color", ha="ha"), size=8)
    + scale_color_identity()
    + scale_fill_identity()
    + scale_size_identity()
    + scale_x_continuous(limits=(-1, staff_width + 1), expand=(0, 0))
    + scale_y_continuous(limits=(bottom - 4.5, 8.0), expand=(0, 0))
    + coord_fixed(ratio=1)
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, ha="center", margin={"t": 4, "b": 2}),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
