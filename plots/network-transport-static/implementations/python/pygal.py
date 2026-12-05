"""anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import math
import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Imprint palette
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
WIDTH = 3200
HEIGHT = 1800
ROUTE_TYPES = {"RE": "Regional Express", "EX": "Express", "LO": "Local"}

# Column names
SOURCE = "source"  # role: source
TARGET = "target"  # role: target
ROUTE_ID = "route_id"  # role: route_id
DEPARTURE = "departure_time"  # role: departure_time
ARRIVAL = "arrival_time"  # role: arrival_time
SRC_X = "source_x"  # role: source_x
SRC_Y = "source_y"  # role: source_y
TGT_X = "target_x"  # role: target_x
TGT_Y = "target_y"  # role: target_y

# Data: regional rail network, one row per train service
services = [
    ("Central Station", "North Park", "RE 1", "06:00", "06:25", 0.08, 0.5, 0.25, 0.2),
    ("Central Station", "South Gate", "RE 2", "06:15", "06:45", 0.08, 0.5, 0.25, 0.8),
    ("North Park", "East Harbor", "RE 1", "06:30", "07:00", 0.25, 0.2, 0.5, 0.3),
    ("North Park", "Airport", "EX 10", "07:00", "07:40", 0.25, 0.2, 0.75, 0.18),
    ("East Harbor", "Airport", "RE 3", "07:10", "07:35", 0.5, 0.3, 0.75, 0.18),
    ("East Harbor", "University", "RE 4", "07:20", "07:50", 0.5, 0.3, 0.75, 0.5),
    ("South Gate", "West Valley", "RE 5", "06:50", "07:25", 0.25, 0.8, 0.5, 0.65),
    ("South Gate", "Riverside", "LO 20", "07:00", "07:20", 0.25, 0.8, 0.5, 0.88),
    ("West Valley", "University", "RE 5", "07:30", "07:55", 0.5, 0.65, 0.75, 0.5),
    ("West Valley", "Industrial Zone", "RE 6", "07:35", "08:00", 0.5, 0.65, 0.75, 0.78),
    ("West Valley", "Riverside", "LO 21", "07:40", "07:55", 0.5, 0.65, 0.5, 0.88),
    ("Airport", "University", "EX 10", "07:45", "08:05", 0.75, 0.18, 0.75, 0.5),
    ("University", "Tech Campus", "EX 11", "08:10", "08:30", 0.75, 0.5, 0.92, 0.5),
    ("University", "Industrial Zone", "RE 7", "08:00", "08:20", 0.75, 0.5, 0.75, 0.78),
    ("Industrial Zone", "Riverside", "RE 8", "08:25", "08:50", 0.75, 0.78, 0.5, 0.88),
]
df = pd.DataFrame(services, columns=[SOURCE, TARGET, ROUTE_ID, DEPARTURE, ARRIVAL, SRC_X, SRC_Y, TGT_X, TGT_Y])

# Plot
PLOT_W, PLOT_H = 2900, 1380  # approximate pixel size of the plot area, for node and arrowhead geometry
NODE_PX = 34
ARROW_PX = 46
OFFSET_PX = 26
PAD = 0.1

x_all = pd.concat([df[SRC_X], df[TGT_X]])
y_all = pd.concat([df[SRC_Y], df[TGT_Y]])
X_LO, X_HI = x_all.min(), x_all.max()
Y_LO, Y_HI = y_all.min(), y_all.max()
X_SPAN, Y_SPAN = (X_HI - X_LO) * (1 + 2 * PAD), (Y_HI - Y_LO) * (1 + 2 * PAD)
X_MIN, Y_MIN = X_LO - (X_HI - X_LO) * PAD, Y_LO - (Y_HI - Y_LO) * PAD


def to_px(x, y):
    # Station coordinates as given, scaled to the plot area in pixels (y grows downward)
    return (x - X_MIN) / X_SPAN * PLOT_W, (y - Y_MIN) / Y_SPAN * PLOT_H


CHAR_PX = 22  # width of one character of pygal's label font at 36 px
TEXT_H = 40
LABEL_DX, LABEL_DY = 37, 37  # pygal draws a label this far right of and below its point


def label_point(cx, cy, text):
    # The data point whose label pygal draws centered on (cx, cy)
    return to_xy(cx - CHAR_PX * len(text) / 2 - LABEL_DX, cy - LABEL_DY)


def crowding(box, segments, boxes):
    # Edge points and text boxes inside a candidate box (padded by 8 px), plus a penalty for leaving the plot
    x0, y0, w, h = box
    hits = 1000 * (x0 < -100 or y0 < 0 or x0 + w > PLOT_W + 100 or y0 + h > PLOT_H)
    for ax, ay, bx, by in segments:
        if not all(map(math.isfinite, (ax, ay, bx, by))):
            continue
        steps = max(int(((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 / 6), 1)
        for k in range(steps + 1):
            px, py = ax + (bx - ax) * k / steps, ay + (by - ay) * k / steps
            hits += x0 - 8 <= px <= x0 + w + 8 and y0 - 8 <= py <= y0 + h + 8
    for bx0, by0, bw, bh in boxes:
        hits += 20 * (x0 < bx0 + bw and bx0 < x0 + w and y0 < by0 + bh and by0 < y0 + h)
    return hits


def to_xy(px, py):
    # Pixels back to the chart's data units (y up, so the first row of the table is at the top)
    return px / PLOT_W, -py / PLOT_H


# Stations derived from the routes: unique names with their position, in first-seen order
stations = dict(
    zip(
        pd.concat([df[SOURCE], df[TARGET]]),
        zip(pd.concat([df[SRC_X], df[TGT_X]]), pd.concat([df[SRC_Y], df[TGT_Y]]), strict=True),
        strict=True,
    )
)

# Route type colors: Imprint positions 1-3, one per type found in the data
route_types = list(dict.fromkeys(df[ROUTE_ID].str.split().str[0]))
STATION_COLOR = IMPRINT[len(route_types)]

# Parallel services between the same station pair are offset perpendicular to the edge
pair_key = df.apply(lambda r: tuple(sorted([r[SOURCE], r[TARGET]])), axis=1)
pair_total = pair_key.map(pair_key.value_counts())
pair_index = pair_key.groupby(pair_key).cumcount()

# One series per route type: every edge is a polyline start -> label point -> tip -> arrowhead wings
paths = {t: [] for t in route_types}
segments, text_boxes = [], []
all_segments = [(*to_px(r[SRC_X], r[SRC_Y]), *to_px(r[TGT_X], r[TGT_Y])) for _, r in df.iterrows()]
for i, route in df.iterrows():
    x1, y1 = to_px(route[SRC_X], route[SRC_Y])
    x2, y2 = to_px(route[TGT_X], route[TGT_Y])
    dx, dy = x2 - x1, y2 - y1
    length = (dx**2 + dy**2) ** 0.5
    ux, uy = dx / length, dy / length
    shift = (pair_index[i] - (pair_total[i] - 1) / 2) * OFFSET_PX
    ox, oy = -uy * shift, ux * shift
    x1, y1 = x1 + ox + ux * NODE_PX, y1 + oy + uy * NODE_PX
    x2, y2 = x2 + ox - ux * NODE_PX, y2 + oy - uy * NODE_PX
    wing_a = (x2 - ux * ARROW_PX - uy * ARROW_PX * 0.45, y2 - uy * ARROW_PX + ux * ARROW_PX * 0.45)
    wing_b = (x2 - ux * ARROW_PX + uy * ARROW_PX * 0.45, y2 - uy * ARROW_PX - ux * ARROW_PX * 0.45)
    label = f"{route[ROUTE_ID]} | {route[DEPARTURE]} → {route[ARRIVAL]}"
    # Label beside its own edge: pushed off the line along the normal (up, or right on a vertical edge)
    # just far enough that the text box clears it
    w = CHAR_PX * len(label)
    nx, ny = -uy, ux
    if ny > 0 or (abs(ny) < 0.3 and nx < 0):
        nx, ny = -nx, -ny
    gap = abs(nx) * w / 2 + abs(ny) * TEXT_H / 2 + 10
    if w > length - 2 * NODE_PX:
        gap += NODE_PX
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    # Whichever side of the edge is less crowded by other edges and labels
    cx, cy = min(
        ((mx + nx * gap, my + ny * gap), (mx - nx * gap, my - ny * gap)),
        key=lambda c: crowding((c[0] - w / 2, c[1] - TEXT_H / 2, w, TEXT_H), all_segments, text_boxes),
    )
    segments.append((x1, y1, x2, y2))
    text_boxes.append((cx - w / 2, cy - TEXT_H / 2, w, TEXT_H))
    route_type = route[ROUTE_ID].split()[0]
    paths[route_type] += [
        to_xy(x1, y1),
        to_xy(x2, y2),
        to_xy(*wing_a),
        to_xy(x2, y2),
        to_xy(*wing_b),
        to_xy(x2, y2),
        None,
        {"value": label_point(cx, cy, label), "label": label},
        None,
    ]

chart_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    value_colors=(INK,) * 4,
    value_label_colors=(INK,) * 4,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*IMPRINT[: len(route_types)], STATION_COLOR),
    title_font_size=58,
    legend_font_size=40,
    value_font_size=36,
    value_label_font_size=36,
    stroke_width=5,
    label_font_size=36,
    major_label_font_size=36,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="0.9",
    stroke_opacity_hover="1",
)

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=chart_style,
    title="network-transport-static · python · pygal · anyplot.ai",
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    xrange=(0, 1),
    range=(-1, 0),
    print_labels=True,
    print_values=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(route_types) + 1,
    legend_box_size=36,
    truncate_legend=-1,
    margin=40,
    spacing=20,
    explicit_size=True,
    allow_interruptions=True,
)
for route_type, points in paths.items():
    chart.add(
        f"{route_type} - {ROUTE_TYPES.get(route_type, route_type)}",
        points,
        stroke_style={"width": 5, "linecap": "round", "linejoin": "round"},
        dots_size=1,
    )

# Station names: below, above, right or left of the node, whichever is least crowded by edges and labels
name_points = []
for name, (sx, sy) in stations.items():
    nx_, ny_ = to_px(sx, sy)
    w = CHAR_PX * len(name)
    reach = NODE_PX + TEXT_H / 2 + 10
    spots = [
        (nx_, ny_ + reach),
        (nx_, ny_ - reach),
        (nx_ + NODE_PX + 14 + w / 2, ny_),
        (nx_ - NODE_PX - 14 - w / 2, ny_),
    ]
    cx, cy = min(
        spots,
        key=lambda c: (
            crowding((c[0] - w / 2, c[1] - TEXT_H / 2, w, TEXT_H), segments, text_boxes) + 0.1 * spots.index(c)
        ),
    )
    text_boxes.append((cx - w / 2, cy - TEXT_H / 2, w, TEXT_H))
    name_points += [None, {"value": label_point(cx, cy, name), "label": name}]
paths[route_types[0]] += name_points
station_points = [{"value": to_xy(*to_px(sx, sy)), "color": STATION_COLOR} for sx, sy in stations.values()]
chart.add("Station", station_points, stroke=False, dots_size=NODE_PX * 0.6)

# Save
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
