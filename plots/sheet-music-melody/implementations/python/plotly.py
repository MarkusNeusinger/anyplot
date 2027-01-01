""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Created: 2027-01-01
"""

import math
import os
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1; the notation itself stays in the ink colour

# Constants: the tune's name, origin, key and time signature (set these for your melody)
TUNE = "Drunken Sailor"
ORIGIN = "Traditional sea shanty, England"
KEY_FIFTHS = 2  # sharps in the key signature (negative for flats): E Dorian, written with two sharps
TIME_SIGNATURE = (4, 4)  # quarter notes per measure over the beat unit
MEASURES_PER_STAFF = 4
SHARP_ORDER = [8, 5, 9, 6, 3, 7, 4]  # F5 C5 G5 D5 A4 E5 B4, in half spaces above E4
FLAT_ORDER = [4, 7, 3, 6, 2, 5, 1]  # B4 E5 A4 D5 G4 C5 F4
LETTERS = "CDEFGAB"
WHOLE, HALF, QUARTER, EIGHTH = 4.0, 2.0, 1.0, 0.5  # note values in quarter notes
SIGN_LIFT = {"♭": 0.45}  # a flat glyph's bowl sits below its centre, so it is raised to meet the note
LENGTH_NAMES = {4: "whole", 3: "dotted half", 2: "half", 1.5: "dotted quarter", 1: "quarter", 0.5: "eighth"}


def ellipse(cx, cy, rx, ry, tilt, n=28):
    """Closed outline of a tilted ellipse, ended by None so several share one trace."""
    t = np.linspace(0, 2 * np.pi, n)
    ex, ey = rx * np.cos(t), ry * np.sin(t)
    return (
        list(cx + ex * math.cos(tilt) - ey * math.sin(tilt)) + [None],
        list(cy + ex * math.sin(tilt) + ey * math.cos(tilt)) + [None],
    )


# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
verse = [
    [("B4", 1), ("B4", 0.5), ("B4", 0.5), ("B4", 1), ("B4", 0.5), ("B4", 0.5)],
    [("B4", 1), ("E4", 1), ("G4", 1), ("B4", 1)],
    [("A4", 1), ("A4", 0.5), ("A4", 0.5), ("A4", 1), ("A4", 0.5), ("A4", 0.5)],
    [("A4", 1), ("D4", 1), ("F#4", 1), ("A4", 1)],
    [("B4", 1), ("B4", 0.5), ("B4", 0.5), ("B4", 1), ("B4", 0.5), ("B4", 0.5)],
    [("B4", 1), ("C#5", 1), ("D5", 1), ("E5", 1)],
    [("D5", 1), ("B4", 1), ("A4", 1), ("F#4", 1)],
    [("E4", 2), ("E4", 2)],
]
chorus = [
    [("B4", 2), ("B4", 2)],
    verse[1],
    [("A4", 2), ("A4", 2)],
    verse[3],
    [("B4", 2), ("B4", 2)],
    verse[5],
    verse[6],
    verse[7],
]
rows = []
for number, notes in enumerate(verse + chorus, start=1):
    onset = 1.0
    for pitch, length in notes:
        rows.append({MEASURE: number, BEAT: onset, PITCH: pitch, DURATION: length})
        onset += length
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
# Geometry is in staff spaces: the bottom line of each staff is y = 0, the top line y = 4,
# and one step of the scale (a "half space") is 0.5.
placed = df.dropna(subset=[MEASURE, BEAT, DURATION])  # a row without a place in time cannot be drawn
events = placed.sort_values([MEASURE, BEAT], kind="stable").reset_index(drop=True)
measures = list(dict.fromkeys(events[MEASURE]))
n_staves = max(1, math.ceil(len(measures) / MEASURES_PER_STAFF))
key_steps = SHARP_ORDER[:KEY_FIFTHS] if KEY_FIFTHS >= 0 else FLAT_ORDER[:-KEY_FIFTHS]
key_letters = {LETTERS[(s + 2) % 7]: (1 if KEY_FIFTHS > 0 else -1) for s in key_steps}

# Pitch → height, accidental shown under the key signature and the measure's earlier signs
steps, signs, names = [], [], []
measure_state, last_measure = {}, None
for measure, pitch in zip(events[MEASURE], events[PITCH], strict=True):
    if measure != last_measure:
        measure_state, last_measure = {}, measure
    match = re.fullmatch(r"\s*([A-Ga-g])([#b♯♭]?)(-?\d)\s*", str(pitch)) if pd.notna(pitch) else None
    if match is None:
        steps.append(None)
        signs.append("")
        names.append("Rest")
        continue
    letter, accidental, octave = match.group(1).upper(), match.group(2), int(match.group(3))
    alter = {"#": 1, "♯": 1, "b": -1, "♭": -1}.get(accidental, 0)
    steps.append(LETTERS.index(letter) + 7 * octave - (2 + 7 * 4))  # half spaces above E4
    in_effect = measure_state.get((letter, octave), key_letters.get(letter, 0))
    signs.append("" if alter == in_effect else {1: "♯", -1: "♭", 0: "♮"}[alter])
    measure_state[(letter, octave)] = alter
    names.append(letter + {1: "♯", -1: "♭", 0: ""}[alter] + str(octave))
events["step"], events["sign"], events["name"] = steps, signs, names

# Canvas: one system per staff, sized to the fixed 800 × 450 layout with equal x and y units
MARGIN = {"l": 24, "r": 24, "t": 58, "b": 10}
plot_w, plot_h = 800 - MARGIN["l"] - MARGIN["r"], 450 - MARGIN["t"] - MARGIN["b"]
SYSTEM = 9.5  # staff spaces from one staff's bottom line to the next one's
unit = min(plot_h / (n_staves * SYSTEM), 13.0)  # css px per staff space
x_span, y_span = plot_w / unit, plot_h / unit
staff_left, staff_right = 0.6, x_span - 0.6
y_top = y_span - 6.5  # bottom line of the first staff, leaving room above it for clef and credit
staff_base = [y_top - i * SYSTEM for i in range(n_staves)]
header_w = 2.6 + 0.85 * len(key_steps)

# Horizontal spacing: each event takes room that grows with its length, but less than in proportion
events["room"] = 1.0 + 1.6 * np.sqrt(events[DURATION].astype(float)) + np.where(events["sign"] != "", 0.9, 0.0)
natural = events.groupby(MEASURE, sort=False)["room"].sum() + 0.7
xs, ys, staff_of = [], [], []
bars = []  # (x, staff index, is the piece's end)
for s in range(n_staves):
    staff_measures = measures[s * MEASURES_PER_STAFF : (s + 1) * MEASURES_PER_STAFF]
    start = staff_left + header_w + (2.0 if s == 0 else 0.0)
    scale = (staff_right - start) / natural[staff_measures].sum()
    for m in staff_measures:
        cursor = start + 0.7 * scale
        for i in events.index[events[MEASURE] == m]:
            lead = 0.9 if events.at[i, "sign"] else 0.0
            xs.append((i, cursor + lead * scale + 0.75))
            cursor += events.at[i, "room"] * scale
            staff_of.append((i, s))
        start += natural[m] * scale
        bars.append((start, s, m == measures[-1]))
events["x"] = pd.Series(dict(xs))
events["staff"] = pd.Series(dict(staff_of))
events["base"] = events["staff"].map(dict(enumerate(staff_base)))
events["y"] = events["base"] + events["step"].astype(float) / 2
lengths = events[DURATION].astype(float)
events["value"] = 2.0 ** np.floor(np.log2(lengths.clip(lower=EIGHTH)))
events["dotted"] = np.isclose(lengths, events["value"] * 1.5)
is_note = events["step"].notna()

# Beams: two eighth notes on a whole beat and the half beat after it, inside one measure
events["stem_dir"] = np.where(events["step"].astype(float) < 4, 1, -1)
beamed = []
for m in measures:
    rows_m = events.index[(events[MEASURE] == m) & is_note & (events["value"] == EIGHTH) & ~events["dotted"]]
    for a, b in zip(rows_m[:-1], rows_m[1:], strict=True):
        on_beat = float(events.at[a, BEAT]).is_integer()
        if on_beat and math.isclose(events.at[b, BEAT], events.at[a, BEAT] + EIGHTH) and b == a + 1:
            da, db = events.at[a, "step"] - 4, events.at[b, "step"] - 4
            far = da if abs(da) > abs(db) else db
            direction = -1 if abs(da) == abs(db) and da * db < 0 else (1 if far < 0 else -1)
            events.loc[[a, b], "stem_dir"] = direction
            beamed.append((a, b))
in_beam = {i for pair in beamed for i in pair}

# Shapes for the traces
line_x, line_y = [], []  # thin: staff lines, ledger lines, bar lines
stem_x, stem_y = [], []
thick_x, thick_y = [], []
fill_x, fill_y = [], []  # filled heads, outer rings of hollow heads, beams, block rests
hole_x, hole_y = [], []  # inside of hollow heads, in the page colour
flag_x, flag_y = [], []
clef_x, clef_y, dot_x, dot_y = [], [], [], []
HEAD_RX, HEAD_RY, TILT = 0.64, 0.44, math.radians(20)
STEM_OFFSET, STEM_LEN = 0.6, 3.5

for base in staff_base:
    for k in range(5):
        line_x += [staff_left, staff_right, None]
        line_y += [base + k, base + k, None]
    # Treble clef as one smooth curve: the curl circles the G line (y = base + 1)
    cx = staff_left + 1.1
    curve = [
        (-0.55, -0.95),
        (-0.35, -1.35),
        (0.1, -1.4),
        (0.38, -0.95),
        (0.3, 0.3),
        (0.18, 2.2),
        (0.12, 3.6),
        (0.3, 4.6),
        (0.45, 5.35),
        (0.25, 5.75),
        (-0.1, 5.45),
        (-0.3, 4.6),
        (-0.15, 3.7),
        (-0.6, 2.9),
        (-0.95, 1.9),
        (-0.85, 0.75),
        (-0.25, 0.1),
        (0.5, 0.1),
        (0.95, 0.75),
        (0.8, 1.55),
        (0.2, 1.8),
        (-0.25, 1.45),
        (-0.15, 0.95),
        (0.25, 0.85),
    ]
    clef_x += [cx + px for px, _ in curve] + [None]
    clef_y += [base + py for _, py in curve] + [None]
    dot_x.append(cx - 0.5)
    dot_y.append(base - 0.9)

for bx, s, final in bars:
    base = staff_base[s]
    if final:
        line_x += [bx - 0.55, bx - 0.55, None]
        line_y += [base, base + 4, None]
        thick_x += [bx - 0.12, bx - 0.12, None]
        thick_y += [base, base + 4, None]
    else:
        line_x += [bx, bx, None]
        line_y += [base, base + 4, None]

for i in events.index[is_note]:
    x, y, step, base = events.at[i, "x"], events.at[i, "y"], int(events.at[i, "step"]), events.at[i, "base"]
    value = events.at[i, "value"]
    ex, ey = ellipse(x, y, HEAD_RX, HEAD_RY, TILT)
    fill_x += ex
    fill_y += ey
    if value >= HALF:
        hx, hy = ellipse(x, y, 0.42, 0.2, math.radians(35))
        hole_x += hx
        hole_y += hy
    for ledger in [*range(-2, step - 1, -2), *range(10, step + 1, 2)]:
        line_x += [x - 0.95, x + 0.95, None]
        line_y += [base + ledger / 2, base + ledger / 2, None]
    if value < WHOLE and i not in in_beam:
        direction = events.at[i, "stem_dir"]
        sx = x + STEM_OFFSET * direction
        tip = y + STEM_LEN * direction
        stem_x += [sx, sx, None]
        stem_y += [y + 0.15 * direction, tip, None]
        if value <= EIGHTH:  # a single eighth: flag on the right side of the stem
            flag_x += [sx, sx + 0.35, sx + 0.95, sx + 0.75, None]
            flag_y += [tip, tip - 0.7 * direction, tip - 1.5 * direction, tip - 2.4 * direction, None]

for a, b in beamed:
    direction = events.at[a, "stem_dir"]
    xa, xb = events.at[a, "x"] + STEM_OFFSET * direction, events.at[b, "x"] + STEM_OFFSET * direction
    ya, yb = events.at[a, "y"], events.at[b, "y"]
    slope = float(np.clip((yb - ya) / (xb - xa) * 0.5, -0.25, 0.25))
    tips = [ya + STEM_LEN * direction, yb + STEM_LEN * direction]
    reach = max(tips[0], tips[1] - slope * (xb - xa)) if direction > 0 else min(tips[0], tips[1] - slope * (xb - xa))
    ta, tb = reach, reach + slope * (xb - xa)
    for sx, y0, t in ((xa, ya, ta), (xb, yb, tb)):
        stem_x += [sx, sx, None]
        stem_y += [y0 + 0.15 * direction, t, None]
    fill_x += [xa, xb, xb, xa, xa, None]
    fill_y += [ta, tb, tb - 0.5 * direction, ta - 0.5 * direction, ta, None]

for i in events.index[~is_note]:  # rests, each its own sign
    x, base, value = events.at[i, "x"], events.at[i, "base"], events.at[i, "value"]
    if value >= HALF:
        top = base + (3 if value >= WHOLE else 2.5)
        fill_x += [x - 0.55, x + 0.55, x + 0.55, x - 0.55, x - 0.55, None]
        fill_y += [top, top, top - 0.5, top - 0.5, top, None]
    elif value >= QUARTER:
        flag_x += [x - 0.15, x + 0.35, x - 0.15, x + 0.35, x - 0.2, x + 0.1, None]
        flag_y += [base + 3.2, base + 2.55, base + 2.0, base + 1.4, base + 1.2, base + 0.75, None]
    else:
        flag_x += [x - 0.45, x - 0.1, x + 0.35, x - 0.15, None]
        flag_y += [base + 2.45, base + 2.3, base + 2.65, base + 1.0, None]
        dot_x.append(x - 0.42)
        dot_y.append(base + 2.55)

dotted = events[events["dotted"]]
dot_x += list(dotted["x"] + 1.15)
dot_y += list(dotted["base"] + (dotted["step"].fillna(5).astype(float) // 2 * 2 + 1) / 2)

fig = go.Figure()
fig.add_trace(go.Scatter(x=fill_x, y=fill_y, fill="toself", fillcolor=INK, line={"width": 0}, mode="lines"))
fig.add_trace(go.Scatter(x=hole_x, y=hole_y, fill="toself", fillcolor=PAGE_BG, line={"width": 0}, mode="lines"))
fig.add_trace(go.Scatter(x=line_x, y=line_y, mode="lines", line={"color": INK, "width": 0.9}))
fig.add_trace(go.Scatter(x=stem_x, y=stem_y, mode="lines", line={"color": INK, "width": 1.3}))
fig.add_trace(go.Scatter(x=thick_x, y=thick_y, mode="lines", line={"color": INK, "width": 4}))
fig.add_trace(go.Scatter(x=flag_x, y=flag_y, mode="lines", line={"color": INK, "width": 2.2, "shape": "spline"}))
fig.add_trace(
    go.Scatter(x=clef_x, y=clef_y, mode="lines", line={"color": INK, "width": 2.4, "shape": "spline", "smoothing": 1.1})
)
fig.add_trace(go.Scatter(x=dot_x, y=dot_y, mode="markers", marker={"color": INK, "size": unit * 0.42}))

# Key signature on every staff, time signature on the first
key_x, key_y = [], []
for base in staff_base:
    for j, step in enumerate(key_steps):
        key_x.append(staff_left + 2.55 + 0.85 * j)
        key_y.append(
            base + step / 2 + (0.45 if KEY_FIFTHS < 0 else -0.33)
        )  # a sharp glyph's centre sits above its text anchor
key_glyph = "♯" if KEY_FIFTHS > 0 else "♭"
signed = events[events["sign"] != ""]
fig.add_trace(
    go.Scatter(
        x=key_x + list(signed["x"] - 1.25),
        y=key_y + list(signed["y"] + signed["sign"].map(SIGN_LIFT).fillna(0.0)),
        text=[key_glyph] * len(key_x) + list(signed["sign"]),
        mode="text",
        textfont={"family": "DejaVu Sans", "size": unit * 2.3, "color": INK},
    )
)
time_x = staff_left + header_w + 0.9
fig.add_trace(
    go.Scatter(
        x=[time_x, time_x],
        y=[staff_base[0] + 3, staff_base[0] + 1],
        text=[str(TIME_SIGNATURE[0]), str(TIME_SIGNATURE[1])],
        mode="text",
        textfont={"family": "DejaVu Serif", "size": unit * 2.45, "color": INK, "weight": "bold"},
    )
)

# Note names below each staff, one row per staff; first measure number above each staff
lowest = events.groupby("staff")["step"].min().reindex(range(n_staves)).astype(float).fillna(0) / 2
name_rows = (np.minimum(-2.2, lowest - 1.5) + pd.Series(staff_base)).to_dict()
names = events[is_note]
fig.add_trace(
    go.Scatter(
        x=names["x"],
        y=names["staff"].map(name_rows),
        text=names["name"].str.replace(r"-?\d+$", "", regex=True),
        mode="text",
        textfont={"size": 10, "color": INK_SOFT},
    )
)
first_measures = [measures[s * MEASURES_PER_STAFF] for s in range(n_staves)]
fig.add_trace(
    go.Scatter(
        x=[staff_left + 0.2] * n_staves,
        y=[base + 6.45 for base in staff_base],  # above the clef's top loop (base + 5.75)
        text=[str(m) for m in first_measures],
        mode="text",
        textposition="middle right",
        textfont={"size": 10, "color": INK_MUTED},
        cliponaxis=False,
    )
)

# Hover: name, length, measure and beat of each note or rest
length_text = [LENGTH_NAMES.get(float(d), f"{float(d):g} quarter notes") for d in lengths]
fig.add_trace(
    go.Scatter(
        x=events["x"],
        y=events["y"].fillna(events["base"] + 2),
        mode="markers",
        marker={"size": unit * 1.5, "color": "rgba(0,0,0,0)"},
        customdata=np.stack([events["name"], length_text, events[MEASURE].astype(str), events[BEAT]], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>Length: %{customdata[1]}<br>"
        "Measure %{customdata[2]}, beat %{customdata[3]}<extra></extra>",
    )
)
for trace in fig.data[:-1]:
    trace.hoverinfo = "skip"

title = f"{TUNE} · sheet-music-melody · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "DejaVu Sans"},
    title={"text": title, "font": {"size": round(16 * min(1.0, 67 / len(title))), "color": INK}, "x": 0.5, "y": 0.965},
    showlegend=False,
    hoverlabel={"bgcolor": PAGE_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 12}},
    xaxis={"range": [0, x_span], "visible": False, "fixedrange": True},
    yaxis={"range": [0, y_span], "visible": False, "fixedrange": True, "scaleanchor": "x", "scaleratio": 1},
    annotations=[
        {
            "text": ORIGIN,
            "x": staff_right,
            "y": staff_base[0] + 5.9,
            "xref": "x",
            "yref": "y",
            "xanchor": "right",
            "showarrow": False,
            "font": {"size": 11, "color": INK_SOFT},
        }
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
