""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per line in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: layout of the schematic in canvas pixels
WIDTH, HEIGHT = 3200, 1800
PLOT_W, PLOT_H = 3080, 1560  # pygal's plot box at this margin, title and one-row bottom legend
PAD_X, PAD_Y = 330, 120  # room around the network for the outermost station names
STROKE = 26  # line stroke width
TRACK_GAP = 34  # distance between the centres of parallel strokes on shared track
STOP_R = 19  # radius of a plain station dot, wider than the stroke
RING = 7  # outline width of station symbols
LABEL_SIZE = 40
LABEL_PAD = 12
STACKED = {"Visitor Centre"}  # names set on two lines at the upper left of their station

# Columns: set these to your table's column names
LINE = "Trail"  # role: line
STOP_ORDER = "Stop order"  # role: stop_order
STATION = "Station"  # role: station
X = "Grid x"  # role: x
Y = "Grid y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("trails.csv")
trails = {
    "Heron Trail": [
        ("Reedbed Gate", 0, 5),
        ("Sedge Pool", 2, 5),
        ("Heron Hide", 4, 5),
        ("Willow Ford", 6, 5),
        ("Visitor Centre", 8, 5),
        ("Oak Meadow", 10, 5),
        ("Kingfisher Bridge", 12, 5),
        ("Badger Wood", 14, 7),
        ("Curlew Point", 16, 7),
    ],
    "Otter Trail": [
        ("Mill Pond", 2, 1),
        ("Alder Carr", 4, 1),
        ("Lily Marsh", 6, 3),
        ("Visitor Centre", 8, 5),
        ("Oak Meadow", 10, 5),
        ("Kingfisher Bridge", 12, 5),
        ("Otter Holt", 14, 3),
        ("", 15, 2),
        ("Saltmarsh Hide", 15, 1),
    ],
    "Eagle Ridge Trail": [
        ("Summit Cairn", 4, 9),
        ("Pine Ridge", 6, 9),
        ("Fern Gully", 8, 7),
        ("Visitor Centre", 8, 5),
        ("Bluebell Glade", 8, 3),
        ("Dragonfly Ponds", 10, 1),
        ("Shingle Beach", 12, 1),
    ],
    "Beaver Trail": [
        ("Beaver Lodge", 2, 9),
        ("Hazel Copse", 2, 7),
        ("Heron Hide", 4, 5),
        ("Lily Marsh", 6, 3),
        ("Toad Crossing", 6, 1),
    ],
}
df = pd.DataFrame(
    [
        (trail, order, station, x, y)
        for trail, stops in trails.items()
        for order, (station, x, y) in enumerate(stops, start=1)
    ],
    columns=[LINE, STOP_ORDER, STATION, X, Y],
)

# Plot: one path per line in stop order; a station on several lines is an interchange
clean = df.dropna(subset=[LINE, X, Y]).copy()
clean[STATION] = clean[STATION].fillna("").astype(str).str.strip()
lines = list(dict.fromkeys(clean[LINE]))
paths = {
    line: list(zip(group[X].astype(float), group[Y].astype(float), group[STATION], strict=True))
    for line, group in clean.sort_values(STOP_ORDER, kind="stable").groupby(LINE, sort=False)
}
named = clean[clean[STATION] != ""]
line_count = named.groupby(STATION, sort=False)[LINE].nunique()
interchanges = set(line_count[line_count > 1].index)

# Equal x and y scales: one pixels-per-unit factor for both axes, network centred in the plot box
x_lo, x_hi = clean[X].min(), clean[X].max()
y_lo, y_hi = clean[Y].min(), clean[Y].max()
ppu = min((PLOT_W - 2 * PAD_X) / max(x_hi - x_lo, 1e-9), (PLOT_H - 2 * PAD_Y) / max(y_hi - y_lo, 1e-9))
x0 = (x_lo + x_hi) / 2 - PLOT_W / (2 * ppu)
y1 = (y_lo + y_hi) / 2 + PLOT_H / (2 * ppu)
gap = TRACK_GAP / ppu

# Shared track: every line on a segment gets its own lane, shifted at right angles to the segment
segment_users = {}
for line, stops in paths.items():
    for (ax, ay, _), (bx, by, _) in zip(stops, stops[1:], strict=False):
        segment_users.setdefault(tuple(sorted([(ax, ay), (bx, by)])), []).append(line)

drawn = {}  # line -> shifted vertices (x, y, station); a lane change adds a short jog under the symbol
for line, stops in paths.items():
    shifts = []
    for (ax, ay, _), (bx, by, _) in zip(stops, stops[1:], strict=False):
        key = tuple(sorted([(ax, ay), (bx, by)]))
        users = segment_users[key]
        (px, py), (qx, qy) = key
        length = np.hypot(qx - px, qy - py) or 1.0
        lane = ((len(users) - 1) / 2 - users.index(line)) * gap
        shifts.append((-(qy - py) / length * lane, (qx - px) / length * lane))
    vertices = []
    for j, (sx, sy, name) in enumerate(stops):
        shift_in = shifts[j - 1] if j > 0 else (shifts[0] if shifts else (0.0, 0.0))
        shift_out = shifts[j] if j < len(shifts) else shift_in
        for dx, dy in dict.fromkeys([shift_in, shift_out]):
            vertices.append((sx + dx, sy + dy, name))
    drawn[line] = vertices

# Station symbols: interchanges span every lane that meets there, plain stations get a dot
station_xy = named.drop_duplicates(STATION).set_index(STATION)[[X, Y]].astype(float)
symbol_r = {}
for name, (sx, sy) in station_xy.iterrows():
    if name in interchanges:
        spread = max(
            np.hypot(vx - sx, vy - sy) for vertices in drawn.values() for vx, vy, vname in vertices if vname == name
        )
        symbol_r[name] = spread * ppu + STROKE / 2 + RING + 4
    else:
        symbol_r[name] = STOP_R

# Station names: try eight spots around each station, keep the first that touches no stroke, symbol or name
strokes_px = [
    ((ax - x0) * ppu, (y1 - ay) * ppu, (bx - x0) * ppu, (y1 - by) * ppu)
    for vertices in drawn.values()
    for (ax, ay, _), (bx, by, _) in zip(vertices, vertices[1:], strict=False)
]
symbols_px = [((sx - x0) * ppu, (y1 - sy) * ppu, symbol_r[name]) for name, (sx, sy) in station_xy.iterrows()]
spots = [(1, 0), (0, -1), (0, 1), (-1, 0), (0.7, -0.7), (0.7, 0.7), (-0.7, -0.7), (-0.7, 0.7)]
spots += [(1.6 * ux, 1.6 * uy) for ux, uy in spots[4:]]  # a farther ring for crowded hubs
placed = []
label_points = []
# Interchanges have the fewest free spots, so their names are placed first
label_order = sorted(station_xy.index, key=lambda n: n not in interchanges)
for name, (sx, sy) in station_xy.loc[label_order].iterrows():
    cx, cy = (sx - x0) * ppu, (y1 - sy) * ppu
    parts = name.split(" ") if name in STACKED else [name]
    w, h = 0.62 * LABEL_SIZE * max(len(p) for p in parts), LABEL_SIZE * len(parts)  # DejaVu Sans: about 0.6 em per char
    g = symbol_r[name] + LABEL_PAD
    best = None
    for rank, (ux, uy) in enumerate([(-0.7, -0.7)] if name in STACKED else spots):
        left = cx + ux * g if ux > 0 else (cx + ux * g - w if ux < 0 else cx - w / 2)
        top = cy + uy * g if uy > 0 else (cy + uy * g - h if uy < 0 else cy - h / 2)
        box = (left, top, left + w, top + h)
        grow = STROKE / 2 + 2  # the box already holds room above the cap height
        hits = sum(
            any(
                box[0] - grow <= ax + (bx - ax) * t <= box[2] + grow
                and box[1] - grow <= ay + (by - ay) * t <= box[3] + grow
                for t in np.linspace(0, 1, 40)
            )
            for ax, ay, bx, by in strokes_px
        )
        hits += sum(
            np.hypot(min(max(ox, box[0]), box[2]) - ox, min(max(oy, box[1]), box[3]) - oy) < orad + 4
            for ox, oy, orad in symbols_px
        )
        hits += sum(
            not (box[2] + LABEL_PAD < p[0] or p[2] + LABEL_PAD < box[0] or box[3] < p[1] or p[3] < box[1])
            for p in placed
        )
        hits += 3 * (box[0] < 0 or box[1] < 0 or box[2] > PLOT_W or box[3] > PLOT_H)
        if best is None or hits < best[0]:
            best = (hits, rank, box)
        if hits == 0:
            break
    box = best[2]
    placed.append(box)
    for k, part in enumerate(parts):
        baseline = box[1] + k * LABEL_SIZE + 0.8 * LABEL_SIZE
        # pygal starts a point's label at (x + size, y + 4/3 size), so the point sits up and left of the text
        label_points.append(
            {
                "value": (x0 + (box[0] - LABEL_SIZE) / ppu, y1 - (baseline - 4 / 3 * LABEL_SIZE) / ppu),
                "label": part,
                "node": {"r": 0, "style": "stroke:none"},
            }
        )

# Chart
title = "Marsh Reserve Trail Map · network-metro-schematic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    font_family="DejaVu Sans, Liberation Sans, sans-serif",
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=LABEL_SIZE,
    value_label_font_size=LABEL_SIZE,
    tooltip_font_size=36,
    value_colors=(INK,) * (len(paths) + 2),  # station names in the text colour
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width=STROKE,  # the line strokes; every station symbol sets its own outline
    stroke_width_hover=STROKE,
)

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=custom_style,
    title=title,
    margin=60,
    # pygal pads each range by 2 % on both sides; shrinking by that much keeps the view at x0..y1
    xrange=(x0 + 0.02 * PLOT_W / ppu / 1.04, x0 + PLOT_W / ppu * 1.02 / 1.04),
    range=(y1 - PLOT_H / ppu * 1.02 / 1.04, y1 - 0.02 * PLOT_H / ppu / 1.04),
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    print_labels=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(paths),
    legend_box_size=STROKE // 2,  # the legend square also takes the stroke width around it
    truncate_legend=-1,
)

for line, vertices in drawn.items():
    chart.add(
        f" {line}",  # an en space clears the legend square's stroke, which pygal sets 5 px from the text
        [
            {
                "value": (vx, vy),
                "formatter": lambda _, n=name, t=line: f"{n} · {t}",
                "node": (
                    {"r": STOP_R, "style": f"stroke:{PAGE_BG};stroke-width:{RING}"}
                    if name and name not in interchanges
                    else {"r": 0, "style": "stroke:none"}
                ),
            }
            for vx, vy, name in vertices
        ],
        stroke=True,
        show_dots=True,
    )

chart.add(
    None,  # interchange symbols: no legend entry, the ringed symbol explains itself
    [
        {
            "value": (sx, sy),
            "formatter": lambda _, n=name: f"{n} · interchange",
            "node": {"r": symbol_r[name], "style": f"fill:{PAGE_BG};stroke:{INK};stroke-width:{RING}"},
        }
        for name, (sx, sy) in station_xy.iterrows()
        if name in interchanges
    ],
    stroke=False,
)

chart.add(None, label_points, stroke=False)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
