""" anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import math
import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per finger, the same in every diagram and in the key
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_FRETS = 4  # fret spaces drawn in every diagram
FINGER_NAMES = {1: "index", 2: "middle", 3: "ring", 4: "little"}
OPEN_MIDI = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}  # standard tuning E2 A2 D3 G3 B3 E4
FLAT_SIGN = "♭"  # a chord named with a flat spells its notes with flats
SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]


def text_on(hex_color):
    """Dark ink on light fills, white on dark fills (relative luminance)."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return "#1A1A17" if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.18 else "#FFFFFF"


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# Chords of the invented song "Lantern over the Old Kiln", one row per string (6 = low E)
shapes = {
    "Am": [(-1, None), (0, None), (2, 2), (2, 3), (1, 1), (0, None)],
    "C": [(-1, None), (3, 3), (2, 2), (0, None), (1, 1), (0, None)],
    "G": [(3, 2), (2, 1), (0, None), (0, None), (0, None), (3, 3)],
    "Em": [(0, None), (2, 2), (2, 3), (0, None), (0, None), (0, None)],
    "Dm": [(-1, None), (-1, None), (0, None), (2, 2), (3, 3), (1, 1)],
    "F (barre)": [(1, 1), (3, 3), (3, 4), (2, 2), (1, 1), (1, 1)],
    "C♯m": [(-1, None), (4, 1), (6, 3), (6, 4), (5, 2), (4, 1)],
    "B♭ (barre)": [(6, 1), (8, 3), (8, 4), (7, 2), (6, 1), (6, 1)],
}
df = pd.DataFrame(
    [
        {CHORD: name, STRING: 6 - i, FRET: fret, FINGER: finger}
        for name, rows in shapes.items()
        for i, (fret, finger) in enumerate(rows)
    ]
).astype({FINGER: "Int64"})

# Plot: reads only df and the constants above
chords = list(dict.fromkeys(df[CHORD].dropna()))
n_rows = math.ceil(len(chords) / 4)
n_cols = math.ceil(len(chords) / n_rows)
CELL_W, CELL_H = 8.2, 7.4
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 20, "r": 20, "t": 56, "b": 62}

x_range = [-1.7, (n_cols - 1) * CELL_W + 5 + 1.7]
y_range = [-(n_rows - 1) * CELL_H - N_FRETS - 1.25, 2.0]
px_per_unit = min(
    (WIDTH - MARGIN["l"] - MARGIN["r"]) / (x_range[1] - x_range[0]),
    (HEIGHT - MARGIN["t"] - MARGIN["b"]) / (y_range[1] - y_range[0]),
)
DOT_R = 0.36  # dot radius in fret spaces: smaller than the space, clear of both fret lines
dot_px = 2 * DOT_R * px_per_unit

shape_list = []
annotations = []
dots = {f: {"x": [], "y": [], "text": [], "hover": []} for f in FINGER_NAMES}
barre_hover = {"x": [], "y": [], "hover": []}
loose = {"x": [], "y": [], "hover": []}
opens = {"x": [], "y": [], "hover": []}
mutes = {"x": [], "y": [], "hover": []}
notes = {"x": [], "y": [], "text": []}

for k, chord in enumerate(chords):
    rows = df[df[CHORD] == chord].dropna(subset=[STRING, FRET])
    rows = rows[rows[STRING].isin(list(OPEN_MIDI))]
    ox = (k % n_cols) * CELL_W
    oy = -(k // n_cols) * CELL_H
    pressed = rows[rows[FRET] > 0]
    top_fret = pressed[FRET].max() if len(pressed) else 0
    start = 1 if top_fret <= N_FRETS else int(pressed[FRET].min())
    names = FLAT_NAMES if FLAT_SIGN in str(chord) else SHARP_NAMES

    # Strings and frets: the top line is the thick nut only when the chord starts at fret 1
    for s in range(len(OPEN_MIDI)):
        shape_list.append(
            {
                "type": "line",
                "x0": ox + s,
                "x1": ox + s,
                "y0": oy,
                "y1": oy - N_FRETS,
                "line": {"color": INK, "width": 1.3},
                "layer": "below",
            }
        )
    for j in range(N_FRETS + 1):
        nut = j == 0 and start == 1
        width = 5.5 if nut else 1.2
        # The nut thickens upward, so a dot on fret 1 keeps its gap to it
        y_line = oy - j + ((5.5 - 1.2) / 2 / px_per_unit if nut else 0)
        shape_list.append(
            {
                "type": "line",
                "x0": ox,
                "x1": ox + 5,
                "y0": y_line,
                "y1": y_line,
                "line": {"color": INK, "width": width},
                "layer": "below",
            }
        )

    annotations.append(
        {
            "x": ox + 2.5,
            "y": oy + 1.45,
            "text": f"<b>{chord}</b>",
            "showarrow": False,
            "font": {"size": 15, "color": INK},
        }
    )
    if start > 1:
        annotations.append(
            {
                "x": ox - DOT_R - 0.3,
                "y": oy - 0.5,
                "text": f"{start} fr",
                "xanchor": "right",
                "showarrow": False,
                "font": {"size": 11, "color": INK_SOFT},
            }
        )

    # Barres: one finger pressing several strings at the same fret
    barre_strings = set()
    for (finger, fret), group in pressed.dropna(subset=[FINGER]).groupby([FINGER, FRET], sort=False):
        if len(group) < 2:
            continue
        x_left, x_right = ox + 6 - group[STRING].max(), ox + 6 - group[STRING].min()
        yc = oy - (fret - start + 0.5)
        color = IMPRINT_PALETTE[int(finger) - 1]
        shape_list.append(
            {
                "type": "rect",
                "x0": x_left,
                "x1": x_right,
                "y0": yc - DOT_R,
                "y1": yc + DOT_R,
                "fillcolor": color,
                "line": {"width": 0},
                "layer": "below",
            }
        )
        for xe in (x_left, x_right):
            shape_list.append(
                {
                    "type": "circle",
                    "x0": xe - DOT_R,
                    "x1": xe + DOT_R,
                    "y0": yc - DOT_R,
                    "y1": yc + DOT_R,
                    "fillcolor": color,
                    "line": {"width": 0},
                    "layer": "below",
                }
            )
        barre_strings.update(group[STRING].astype(int))
        strings_txt = f"strings {int(group[STRING].max())}–{int(group[STRING].min())}"
        barre_text = f"{chord}: barre, finger {int(finger)}, fret {int(fret)}, {strings_txt}"
        steps = int(round((x_right - x_left) / 0.25))
        for i in range(steps + 1):
            barre_hover["x"].append(x_left + (x_right - x_left) * i / steps)
            barre_hover["y"].append(yc)
            barre_hover["hover"].append(barre_text)
        d = dots[int(finger)]
        d["x"].append((x_left + x_right) / 2)
        d["y"].append(yc)
        d["text"].append(str(int(finger)))
        d["hover"].append(f"{chord}: barre, finger {int(finger)}, fret {int(fret)}, {strings_txt}")

    for _, row in rows.iterrows():
        s, fret = int(row[STRING]), int(row[FRET])
        x = ox + 6 - s
        if fret < 0:
            mutes["x"].append(x)
            mutes["y"].append(oy + 0.65)
            mutes["hover"].append(f"{chord}: string {s} not played")
            continue
        notes["x"].append(x)
        notes["y"].append(oy - N_FRETS - 0.55)
        notes["text"].append(names[(OPEN_MIDI[s] + fret) % 12])
        if fret == 0:
            opens["x"].append(x)
            opens["y"].append(oy + 0.65)
            opens["hover"].append(f"{chord}: string {s} open")
        elif s not in barre_strings:
            yc = oy - (fret - start + 0.5)
            if pd.isna(row[FINGER]):
                loose["x"].append(x)
                loose["y"].append(yc)
                loose["hover"].append(f"{chord}: string {s}, fret {fret}")
            else:
                f = int(row[FINGER])
                dots[f]["x"].append(x)
                dots[f]["y"].append(yc)
                dots[f]["text"].append(str(f))
                dots[f]["hover"].append(f"{chord}: string {s}, fret {fret}, finger {f}")

fig = go.Figure()
# Invisible points along each barre, so its hover text shows along the whole bar
fig.add_trace(
    go.Scatter(
        x=barre_hover["x"],
        y=barre_hover["y"],
        mode="markers",
        marker={"size": dot_px, "opacity": 0},
        hovertext=barre_hover["hover"],
        hoverinfo="text",
        showlegend=False,
    )
)
for f, name in FINGER_NAMES.items():
    color = IMPRINT_PALETTE[f - 1]
    fig.add_trace(
        go.Scatter(
            x=dots[f]["x"],
            y=dots[f]["y"],
            mode="markers+text",
            name=f"{f} {name}",
            text=dots[f]["text"],
            textfont={"size": 11, "color": text_on(color), "weight": "bold"},
            marker={"size": dot_px, "color": color, "line": {"width": 0}},
            hovertext=dots[f]["hover"],
            hoverinfo="text",
        )
    )
fig.add_trace(
    go.Scatter(
        x=loose["x"],
        y=loose["y"],
        mode="markers",
        marker={"size": dot_px, "color": INK},
        hovertext=loose["hover"],
        hoverinfo="text",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=opens["x"],
        y=opens["y"],
        mode="markers",
        name="open string, rings",
        marker={"size": dot_px * 0.62, "symbol": "circle-open", "color": INK, "line": {"width": 1.8}},
        hovertext=opens["hover"],
        hoverinfo="text",
    )
)
fig.add_trace(
    go.Scatter(
        x=mutes["x"],
        y=mutes["y"],
        mode="markers",
        name="string not played",
        marker={"size": dot_px * 0.62, "symbol": "x-thin-open", "color": INK, "line": {"width": 2.2}},
        hovertext=mutes["hover"],
        hoverinfo="text",
    )
)
fig.add_trace(
    go.Scatter(
        x=notes["x"],
        y=notes["y"],
        mode="text",
        text=notes["text"],
        textfont={"size": 10, "color": INK_SOFT},
        hoverinfo="skip",
        showlegend=False,
    )
)

title = "Chords of the invented song “Lantern over the Old Kiln” · guitar-chord-chart · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    title={
        "text": title,
        "x": 0.5,
        "xanchor": "center",
        "font": {"size": max(11, round(16 * min(1, 67 / len(title)))), "color": INK},
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    shapes=shape_list,
    annotations=annotations,
    xaxis={"range": x_range, "visible": False, "constrain": "domain"},
    yaxis={"range": y_range, "visible": False, "scaleanchor": "x", "scaleratio": 1, "constrain": "domain"},
    showlegend=True,
    legend={
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.02,
        "yanchor": "top",
        "title": {"text": "Key · finger: ", "font": {"size": 11, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
        "itemclick": False,
        "itemdoubleclick": False,
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
