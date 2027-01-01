""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from scipy.interpolate import make_interp_spline
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions; the notation itself stays in INK
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the tune's name, origin, key and time signature (constants of the chart, not columns)
TUNE = "Ode to Joy"
ORIGIN = "Ludwig van Beethoven, 1824"
KEY = "D major"
TIME_SIGNATURE = (4, 4)  # counts quarter notes
MEASURES_PER_STAFF = 4
STAFF_GAP = 10.0  # distance between the bottom lines of two staves, in line spaces
LETTER_INDEX = {letter: i for i, letter in enumerate("CDEFGAB")}
EIGHTH, WHOLE = 0.5, 4  # note values in quarter notes
KEY_SHARPS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7}
KEY_FLATS = {"F": 1, "Bb": 2, "Eb": 3, "Ab": 4, "Db": 5, "Gb": 6, "Cb": 7}
SHARP_ORDER = [("F", 8), ("C", 5), ("G", 9), ("D", 6), ("A", 3), ("E", 7), ("B", 4)]  # treble-clef steps from E4
FLAT_ORDER = [("B", 4), ("E", 7), ("A", 3), ("D", 6), ("G", 2), ("C", 5), ("F", 1)]
LENGTHS = {
    4: "whole",
    3: "dotted half",
    2: "half",
    1.5: "dotted quarter",
    1: "quarter",
    0.75: "dotted eighth",
    0.5: "eighth",
}
SIGN_TEXT = {1: "♯", -1: "♭", 0: "♮"}
HEAD_W, HEAD_H, HEAD_TILT = 1.32, 1.0, 0.35  # note head in line spaces, tilt in radians
STEM = 3.5


def sign_shapes(alter, x, y):
    """Thin strokes, thick strokes and curves (x0, y0, x1, y1[, cx0, cy0, cx1, cy1]) of a sharp, flat or natural."""
    if alter == 1:
        thin = [(x - 0.18, y - 1.2, x - 0.18, y + 1.3), (x + 0.18, y - 1.3, x + 0.18, y + 1.2)]
        thick = [(x - 0.45, y - 0.45, x + 0.45, y - 0.2), (x - 0.45, y + 0.2, x + 0.45, y + 0.45)]
        return thin, thick, []
    if alter == -1:
        bowl = [(x - 0.3, y + 0.15, x - 0.3, y - 0.5, x + 0.55, y + 0.75, x + 0.45, y - 0.25)]
        return [(x - 0.3, y - 0.5, x - 0.3, y + 2.0)], [], bowl
    thin = [(x - 0.22, y - 0.45, x - 0.22, y + 1.3), (x + 0.22, y - 1.3, x + 0.22, y + 0.45)]
    thick = [(x - 0.22, y - 0.45, x + 0.22, y - 0.25), (x - 0.22, y + 0.25, x + 0.22, y + 0.45)]
    return thin, thick, []


# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
# The Ode to Joy theme in D major, as it is sung; rows are (measure, beat, pitch, duration)
melody = [
    (1, 1, "F#4", 1), (1, 2, "F#4", 1), (1, 3, "G4", 1), (1, 4, "A4", 1),
    (2, 1, "A4", 1), (2, 2, "G4", 1), (2, 3, "F#4", 1), (2, 4, "E4", 1),
    (3, 1, "D4", 1), (3, 2, "D4", 1), (3, 3, "E4", 1), (3, 4, "F#4", 1),
    (4, 1, "F#4", 1.5), (4, 2.5, "E4", 0.5), (4, 3, "E4", 2),
    (5, 1, "F#4", 1), (5, 2, "F#4", 1), (5, 3, "G4", 1), (5, 4, "A4", 1),
    (6, 1, "A4", 1), (6, 2, "G4", 1), (6, 3, "F#4", 1), (6, 4, "E4", 1),
    (7, 1, "D4", 1), (7, 2, "D4", 1), (7, 3, "E4", 1), (7, 4, "F#4", 1),
    (8, 1, "E4", 1.5), (8, 2.5, "D4", 0.5), (8, 3, "D4", 2),
    (9, 1, "E4", 1), (9, 2, "E4", 1), (9, 3, "F#4", 1), (9, 4, "D4", 1),
    (10, 1, "E4", 1), (10, 2, "F#4", 0.5), (10, 2.5, "G4", 0.5), (10, 3, "F#4", 1), (10, 4, "D4", 1),
    (11, 1, "E4", 1), (11, 2, "F#4", 0.5), (11, 2.5, "G4", 0.5), (11, 3, "F#4", 1), (11, 4, "E4", 1),
    (12, 1, "D4", 1), (12, 2, "E4", 1), (12, 3, "A3", 2),
    (13, 1, "F#4", 1), (13, 2, "F#4", 1), (13, 3, "G4", 1), (13, 4, "A4", 1),
    (14, 1, "A4", 1), (14, 2, "G4", 1), (14, 3, "F#4", 1), (14, 4, "E4", 1),
    (15, 1, "D4", 1), (15, 2, "D4", 1), (15, 3, "E4", 1), (15, 4, "F#4", 1),
    (16, 1, "E4", 1.5), (16, 2.5, "D4", 0.5), (16, 3, "D4", 2),
]  # fmt: skip
df = pd.DataFrame(melody, columns=[MEASURE, BEAT, PITCH, DURATION])

# Plot: reads only df and the constants above
notes = df.dropna(subset=[MEASURE, BEAT, DURATION]).copy()
notes = notes[notes[DURATION] > 0].sort_values([MEASURE, BEAT], kind="stable").reset_index(drop=True)
notes[MEASURE] = notes[MEASURE].astype(int)

# Note type: the nearest written length (whole … eighth, dotted or not)
written = np.array(list(LENGTHS))
nearest = written[np.argmin(np.abs(np.log2(notes[DURATION].to_numpy(float)[:, None] / written[None, :])), axis=1)]
notes["value"] = nearest
notes["dotted"] = np.isin(nearest, [3, 1.5, 0.75])
notes["base"] = np.where(notes["dotted"], nearest / 1.5, nearest)

# Pitch: letter, accidental and octave; the height counts scale steps from E4 on the bottom line
parsed = notes[PITCH].astype("string").str.strip().str.extract(r"^([A-Ga-g])([#b♯♭]?)(-?\d)$")
notes["is_rest"] = parsed[0].isna().to_numpy()
notes["letter"] = parsed[0].str.upper()
notes["alter"] = parsed[1].map({"#": 1, "♯": 1, "b": -1, "♭": -1, "": 0}).fillna(0).astype(int)
notes["octave"] = pd.to_numeric(parsed[2], errors="coerce")
notes["step"] = (notes["octave"] * 7 + notes["letter"].map(LETTER_INDEX) - (4 * 7 + LETTER_INDEX["E"])).fillna(4)

# Key signature and printed accidentals (an accidental holds for its letter and octave to the bar line)
key_root = KEY.split()[0]
key_alters = {letter: 1 for letter, _ in SHARP_ORDER[: KEY_SHARPS.get(key_root, 0)]}
key_alters.update({letter: -1 for letter, _ in FLAT_ORDER[: KEY_FLATS.get(key_root, 0)]})
key_signs = SHARP_ORDER[: KEY_SHARPS.get(key_root, 0)] or FLAT_ORDER[: KEY_FLATS.get(key_root, 0)]
key_alter = 1 if KEY_SHARPS.get(key_root, 0) else -1
notes["printed"] = None
for _, rows in notes.groupby(MEASURE, sort=False):
    current = {}
    for idx in rows.index[~rows["is_rest"].to_numpy()]:
        name = (notes.at[idx, "letter"], notes.at[idx, "octave"])
        before = current.get(name, key_alters.get(name[0], 0))
        if notes.at[idx, "alter"] != before:
            notes.at[idx, "printed"] = int(notes.at[idx, "alter"])
        current[name] = notes.at[idx, "alter"]

# Colour: a measure that returns at the same place of an earlier staff
measure_ids = list(dict.fromkeys(notes[MEASURE]))
content = {
    m: tuple(map(tuple, rows[[BEAT, PITCH, DURATION]].astype(str).to_numpy())) for m, rows in notes.groupby(MEASURE)
}
repeated = {
    m
    for i, m in enumerate(measure_ids)
    if any(content[m] == content[measure_ids[k]] for k in range(i % MEASURES_PER_STAFF, i, MEASURES_PER_STAFF))
}
notes["color"] = np.where(notes[MEASURE].isin(repeated), IMPRINT_PALETTE[0], INK)

# Horizontal layout: each note takes room that grows with its length, an accidental adds room before it
notes["slot"] = (
    2.0 + 2.2 * np.sqrt(notes["value"]) + np.where(notes["printed"].notna(), 1.3, 0.0) + notes["dotted"] * 0.6
)
measure_width = (notes.groupby(MEASURE, sort=False)["slot"].sum() + 1.6).reindex(measure_ids)
staff_of = {m: i // MEASURES_PER_STAFF for i, m in enumerate(measure_ids)}
n_staves = max(staff_of.values()) + 1
clef_w = 3.4
key_w = 1.1 * len(key_signs) + 0.6
time_w = 2.6
header = [clef_w + key_w + (time_w if s == 0 else 0.0) for s in range(n_staves)]
natural = [header[s] + measure_width[[m for m in measure_ids if staff_of[m] == s]].sum() for s in range(n_staves)]

# Canvas: one line space in pixels, chosen so that the widest staff and all staves fit
W, H = 3200, 1800
BORDER_L, BORDER_R, BORDER_T, BORDER_B = 110, 110, 150, 60
frame_w, frame_h = W - BORDER_L - BORDER_R, H - BORDER_T - BORDER_B
top_room, bottom_room = 5.5, 2.2
needed_h = top_room + (n_staves - 1) * STAFF_GAP + 4.0 + bottom_room
unit = min(frame_h / needed_h, frame_w / max(natural))
staff_w = frame_w / unit
y_top = 4.0 + top_room
y_bottom = y_top - frame_h / unit

# Place each measure: its natural width stretched so that every staff ends at the same x
measure_x0, measure_scale = {}, {}
for s in range(n_staves):
    members = [m for m in measure_ids if staff_of[m] == s]
    scale = (staff_w - header[s]) / measure_width[members].sum()
    x = header[s]
    for m in members:
        measure_x0[m], measure_scale[m] = x, scale
        x += measure_width[m] * scale

notes["staff"] = notes[MEASURE].map(staff_of)
notes["base_y"] = -notes["staff"] * STAFF_GAP
notes["y"] = notes["base_y"] + notes["step"] * 0.5
cumulative = notes.groupby(MEASURE, sort=False)["slot"].cumsum() - notes["slot"]
scale = notes[MEASURE].map(measure_scale)
notes["x"] = notes[MEASURE].map(measure_x0) + (1.0 + cumulative) * scale + np.where(notes["printed"].notna(), 1.3, 0.0)
notes["x"] += HEAD_W / 2 + np.where(notes["base"] >= 4, 0.15, 0.0)

# Stems: up on the right below the middle line, down on the left from it; eighth pairs in one beat share a beam
notes["stem_dir"] = np.where(notes["step"] < 4, 1, -1)
notes["beam_with"] = -1
eighths = (notes["base"] == EIGHTH) & ~notes["dotted"] & ~notes["is_rest"]
for i in range(len(notes) - 1):
    a, b = notes.loc[i], notes.loc[i + 1]
    pair = eighths[i] and eighths[i + 1] and a[MEASURE] == b[MEASURE]
    if pair and a[BEAT] % 1 == 0 and abs(b[BEAT] - a[BEAT] - 0.5) < 1e-9 and notes.at[i, "beam_with"] < 0:
        far = (a["step"] - 4, b["step"] - 4)
        shared = -1 if abs(far[0]) == abs(far[1]) and far[0] * far[1] < 0 else (1 if max(far, key=abs) < 0 else -1)
        notes.loc[[i, i + 1], "stem_dir"] = shared
        notes.at[i, "beam_with"], notes.at[i + 1, "beam_with"] = i + 1, i
stemmed = ~notes["is_rest"] & (notes["base"] < 4)
notes["stem_x"] = notes["x"] + notes["stem_dir"] * HEAD_W * 0.46
notes["stem_y0"] = notes["y"] + notes["stem_dir"] * 0.18
notes["stem_y1"] = notes["y"] + notes["stem_dir"] * STEM
beams = []
for i in notes.index[notes["beam_with"] > notes.index]:
    j = notes.at[i, "beam_with"]
    up = notes.at[i, "stem_dir"] == 1
    slant = float(np.clip(notes.at[j, "y"] - notes.at[i, "y"], -1.0, 1.0)) * 0.5
    if up:
        base = max(notes.at[i, "y"], notes.at[j, "y"]) + STEM
        tips = (base - max(slant, 0.0), base + min(slant, 0.0))
    else:
        base = min(notes.at[i, "y"], notes.at[j, "y"]) - STEM
        tips = (base - min(slant, 0.0), base + max(slant, 0.0))
    notes.at[i, "stem_y1"], notes.at[j, "stem_y1"] = tips
    thick = -0.5 if up else 0.5
    x0, x1 = notes.at[i, "stem_x"], notes.at[j, "stem_x"]
    beams.append(([x0, x1, x1, x0], [tips[0], tips[1], tips[1] + thick, tips[0] + thick], notes.at[i, "color"]))

# Strokes of the notation: staff lines, ledger lines, bar lines, stems, flags, accidentals, rests
thin, thick, curves = [], [], []
for s in range(n_staves):
    base_y = -s * STAFF_GAP
    thin += [(0.0, base_y + k, staff_w, base_y + k, INK) for k in range(5)]
    members = [m for m in measure_ids if staff_of[m] == s]
    for m in members[:-1]:
        x_bar = measure_x0[m] + measure_width[m] * measure_scale[m]
        thin.append((x_bar, base_y, x_bar, base_y + 4, INK))
    if s < n_staves - 1:
        thin.append((staff_w, base_y, staff_w, base_y + 4, INK))
    for k, (_, step) in enumerate(key_signs):
        sx = clef_w + 0.5 + 1.1 * k
        a_thin, a_thick, a_curves = sign_shapes(key_alter, sx, base_y + step * 0.5)
        thin += [(*seg, INK) for seg in a_thin]
        thick += [(*seg, INK) for seg in a_thick]
        curves += [(*cv, INK) for cv in a_curves]

for row in notes[~notes["is_rest"]].itertuples():
    for ledger in [*range(-2, int(row.step) - 1, -2), *range(10, int(row.step) + 1, 2)]:
        ly = row.base_y + ledger * 0.5
        thin.append((row.x - HEAD_W * 0.85, ly, row.x + HEAD_W * 0.85, ly, INK))
    if row.base < WHOLE:
        thin.append((row.stem_x, row.stem_y0, row.stem_x, row.stem_y1, row.color))
    if row.base == EIGHTH and row.beam_with < 0:
        drop = -row.stem_dir
        curves.append(
            (row.stem_x, row.stem_y1, row.stem_x + 0.95, row.stem_y1 + drop * 2.4,
             row.stem_x + 0.15, row.stem_y1 + drop * 1.0, row.stem_x + 1.35, row.stem_y1 + drop * 1.3, row.color)
        )  # fmt: skip
    if pd.notna(row.printed):
        a_thin, a_thick, a_curves = sign_shapes(int(row.printed), row.x - HEAD_W / 2 - 0.85, row.y)
        thin += [(*seg, row.color) for seg in a_thin]
        thick += [(*seg, row.color) for seg in a_thick]
        curves += [(*cv, row.color) for cv in a_curves]

rest_marks, rest_boxes = [], []
for row in notes[notes["is_rest"]].itertuples():
    mid = row.base_y + 2.0
    if row.base >= 4:
        rest_boxes.append((row.x, row.base_y + 2.75, 1.2, 0.5))
    elif row.base >= 2:
        rest_boxes.append((row.x, row.base_y + 2.25, 1.2, 0.5))
    elif row.base >= 1:
        rest_marks.append(
            ([row.x - 0.3, row.x + 0.35, row.x - 0.25, row.x + 0.35, row.x - 0.15, row.x + 0.1],
             [mid + 1.5, mid + 0.6, mid - 0.1, mid - 0.8, mid - 1.0, mid - 1.5])
        )  # fmt: skip
    else:
        rest_marks.append(([row.x + 0.45, row.x - 0.2], [mid + 0.6, mid - 1.0]))
        rest_boxes.append((row.x - 0.15, mid + 0.55, 0.35, 0.35))

# Dots stand in a space to the right of the head: a note on a line has its dot in the space above
dotted = notes[notes["dotted"]]
dot_x = dotted["x"] + HEAD_W / 2 + 0.55
dot_y = dotted["y"] + np.where(dotted["step"] % 2 == 0, 0.5, 0.0)

# Treble clef: one smooth curve whose curl circles the G line and which reaches past both outer lines
clef_pts = np.array(
    [(0.62, 1.42), (0.25, 1.3), (0.18, 0.85), (0.6, 0.5), (1.15, 0.75), (1.3, 1.45), (0.9, 2.05), (0.2, 2.05),
     (-0.35, 1.5), (-0.4, 0.6), (0.15, -0.05), (0.95, -0.2), (1.6, 0.35), (1.75, 1.3), (1.4, 2.25), (0.75, 3.05),
     (0.3, 3.9), (0.3, 4.95), (0.75, 5.75), (1.12, 5.2), (0.95, 4.3), (0.75, 3.2), (0.7, 1.0), (0.78, -0.6),
     (0.62, -1.35), (0.15, -1.55), (-0.18, -1.2)]
)  # fmt: skip
t = np.linspace(0, 1, len(clef_pts))
clef_curve = make_interp_spline(t, clef_pts, k=3)(np.linspace(0, 1, 500))

# Figure
title = f"{TUNE} · sheet-music-melody · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    title=title,
    x_axis_type=None,
    y_axis_type=None,
    x_range=Range1d(0.0, staff_w),
    y_range=Range1d(y_bottom, y_top),
    toolbar_location=None,
    min_border_left=BORDER_L,
    min_border_right=BORDER_R,
    min_border_top=BORDER_T,
    min_border_bottom=BORDER_B,
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.grid.visible = False
p.title.text_color = INK
p.title.text_font_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"
p.title.align = "center"

px = unit  # screen pixels per line space
p.segment(
    x0=[s[0] for s in thin], y0=[s[1] for s in thin], x1=[s[2] for s in thin], y1=[s[3] for s in thin],
    line_color=[s[4] for s in thin], line_width=max(2.5, px * 0.08),
)  # fmt: skip
p.segment(
    x0=[s[0] for s in thick], y0=[s[1] for s in thick], x1=[s[2] for s in thick], y1=[s[3] for s in thick],
    line_color=[s[4] for s in thick], line_width=px * 0.28,
)  # fmt: skip
p.bezier(
    x0=[c[0] for c in curves], y0=[c[1] for c in curves], x1=[c[2] for c in curves], y1=[c[3] for c in curves],
    cx0=[c[4] for c in curves], cy0=[c[5] for c in curves], cx1=[c[6] for c in curves], cy1=[c[7] for c in curves],
    line_color=[c[8] for c in curves], line_width=px * 0.2,
)  # fmt: skip
for poly_x, poly_y, colour in beams:
    p.patch(poly_x, poly_y, fill_color=colour, line_color=colour, line_width=1)
for marks_x, marks_y in rest_marks:
    p.line(marks_x, marks_y, line_color=INK, line_width=px * 0.22, line_join="round")
if rest_boxes:
    p.rect(*map(list, zip(*rest_boxes, strict=True)), fill_color=INK, line_color=INK)

# Final bar: a thin and a thick line end the piece
end_y = -(n_staves - 1) * STAFF_GAP
p.segment(
    x0=[staff_w - 0.75], y0=[end_y], x1=[staff_w - 0.75], y1=[end_y + 4], line_color=INK, line_width=max(2.5, px * 0.08)
)
p.quad(left=[staff_w - 0.4], right=[staff_w], bottom=[end_y], top=[end_y + 4], fill_color=INK, line_color=None)

# Clefs, time signature, measure numbers and the origin of the tune
for s in range(n_staves):
    base_y = -s * STAFF_GAP
    p.line(clef_curve[:, 0] + 1.1, clef_curve[:, 1] + base_y, line_color=INK, line_width=px * 0.2, line_cap="round")
    p.scatter([1.1 - 0.12], [base_y - 1.15], size=px * 0.55, color=INK)
    if s > 0:
        first = next(m for m in measure_ids if staff_of[m] == s)
        p.text([0.0], [base_y + 6.1], text=[str(first)], text_font_size="28pt",
               text_color=INK_SOFT, text_baseline="bottom", text_font_style="italic")  # fmt: skip
time_x = clef_w + key_w + time_w / 2 - 0.3
p.text([time_x, time_x], [3.0, 1.0], text=[str(TIME_SIGNATURE[0]), str(TIME_SIGNATURE[1])], text_align="center",
       text_baseline="middle", text_font_size=f"{round(px * 2.6)}px", text_font_style="bold", text_color=INK,
       text_font={"value": "serif"})  # fmt: skip
p.text([staff_w], [6.7], text=[ORIGIN], text_align="right", text_baseline="middle",
       text_font_size="30pt", text_color=INK_SOFT, text_font_style="italic")  # fmt: skip

# Dots and note heads (filled for quarter and eighth, hollow for half and whole)
p.scatter(dot_x, dot_y, size=px * 0.38, color=notes.loc[dotted.index, "color"].tolist())
heads = notes[~notes["is_rest"]].copy()
heads["fill"] = np.where(heads["base"] <= 1, heads["color"], PAGE_BG)
heads["fill_alpha"] = np.where(heads["base"] <= 1, 1.0, 0.0)
heads["name"] = (
    heads["letter"]
    + heads["alter"].map(lambda a: {1: "♯", -1: "♭"}.get(a, ""))
    + heads["octave"].astype("Int64").astype(str)
)
heads["length"] = heads["value"].map(LENGTHS)
heads["width"] = np.where(heads["base"] >= WHOLE, HEAD_W * 1.25, HEAD_W)
heads["angle"] = np.where(heads["base"] >= WHOLE, 0.0, HEAD_TILT)
heads["ring"] = np.where(heads["base"] >= WHOLE, px * 0.26, px * 0.17)
head_source = ColumnDataSource(
    heads[["x", "y", "fill", "fill_alpha", "color", "name", "length", "width", "angle", "ring", MEASURE, BEAT]]
)
head_renderer = p.ellipse(
    x="x", y="y", width="width", height=HEAD_H, angle="angle", source=head_source, fill_color="fill",
    fill_alpha="fill_alpha", line_color="color", line_width="ring",
)  # fmt: skip
head_tooltips = [
    ("Note", "@name"),
    ("Length", "@length"),
    (MEASURE, f"@{{{MEASURE}}}"),
    (BEAT, f"@{{{BEAT}}}{{0.[0]}}"),
]
rest_tooltips = [("Rest", "@length"), (MEASURE, f"@{{{MEASURE}}}"), (BEAT, f"@{{{BEAT}}}{{0.[0]}}")]
p.add_tools(HoverTool(renderers=[head_renderer], tooltips=head_tooltips))

rests = notes[notes["is_rest"]].copy()
if len(rests):
    rests["length"] = rests["value"].map(LENGTHS)
    rests["hit_y"] = rests["base_y"] + 2.0
    rest_renderer = p.rect(x="x", y="hit_y", width=1.4, height=3.0, source=ColumnDataSource(rests[["x", "hit_y", "length", MEASURE, BEAT]]),
                           fill_alpha=0.0, line_alpha=0.0)  # fmt: skip
    p.add_tools(HoverTool(renderers=[rest_renderer], tooltips=rest_tooltips))

# Key: what the colour marks
if repeated:
    p.ellipse([0.9], [6.7], width=HEAD_W, height=HEAD_H, angle=HEAD_TILT, color=IMPRINT_PALETTE[0])
    p.text([1.9], [6.7], text=["Returning phrase: the same measure as on an earlier staff"], text_baseline="middle",
           text_font_size="30pt", text_color=INK_SOFT)  # fmt: skip

# Save: interactive HTML, then a screenshot of it at the exact canvas size
output_file(f"plot-{THEME}.html", title=title)
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
