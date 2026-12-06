""" anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-06
"""

import os
import re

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
LABEL_FONT = 38
CHAR_W = 0.53  # average glyph width of the sans-serif labels, as a share of the font size
NODE_R = 34
OFFSET_STEP = 30
PAD = 0.07  # share of the stations' extent kept free around them, so the outer names fit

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
# Stations derived from the routes: unique names with their position, in first-seen order;
# a row without the station's coordinates places nothing
stations = {
    str(name): (float(x), float(y))
    for name, x, y in zip(
        pd.concat([df[SOURCE], df[TARGET]]),
        pd.concat([df[SRC_X], df[TGT_X]]),
        pd.concat([df[SRC_Y], df[TGT_Y]]),
        strict=True,
    )
    if pd.notna(x) and pd.notna(y)
}
departures = df[SOURCE].value_counts()
arrivals = df[TARGET].value_counts()

# The view spans the stations' own extent plus a margin, so the network fills the canvas below the title
xs = [x for x, _ in stations.values()]
ys = [y for _, y in stations.values()]
x_pad = (max(xs) - min(xs)) * PAD or 0.1
y_pad = (max(ys) - min(ys)) * PAD or 0.1
x_view = (min(xs) - x_pad, max(xs) + x_pad)
y_view = (min(ys) - y_pad, max(ys) + y_pad)

# Route type: the identifier's prefix ("RE 1" is a Regional Express); colors are Imprint positions in order,
# one per type found in the data, and the stations are drawn in ink
route_type = df[ROUTE_ID].fillna("").astype(str).str.split().str[0].fillna("other")
route_types = list(dict.fromkeys(route_type))
route_colors = {t: IMPRINT[i % len(IMPRINT)] for i, t in enumerate(route_types)}
series_names = {t: f"{t} - {ROUTE_TYPES.get(t, t)}" for t in route_types}

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*route_colors.values(), INK),
    value_colors=(INK,) * (len(route_types) + 1),
    font_family="sans-serif",
    title_font_size=60,
    legend_font_size=42,
    value_label_font_size=LABEL_FONT,
    value_font_size=LABEL_FONT,
    tooltip_font_size=36,
    stroke_width=6,
    stroke_width_hover=9,
    opacity="0.9",
    opacity_hover="1",
)
chart_options = {
    "width": WIDTH,
    "height": HEIGHT,
    "style": custom_style,
    "title": "network-transport-static · python · pygal · anyplot.ai",
    "xrange": x_view,
    "range": y_view,
    "inverse_y_axis": True,
    "show_x_labels": False,
    "show_y_labels": False,
    "show_x_guides": False,
    "show_y_guides": False,
    "legend_at_bottom": True,
    "legend_at_bottom_columns": len(route_types) + 1,
    "legend_box_size": 40,
    "allow_interruptions": True,
    "print_labels": True,
    "margin": 30,
    "spacing": 24,
}

# pygal fits the view into the plot box with an inner margin of its own; one probe render with the same series
# (route lines from station to station, the view's corners as the station series) gives the exact pixel frame,
# so offsets, arrowheads and labels can be laid out in pixels
probe = pygal.XY(**chart_options)
for prefix, name in series_names.items():
    rows = df[route_type == prefix].dropna(subset=[SRC_X, SRC_Y, TGT_X, TGT_Y])
    ends = zip(rows[SRC_X], rows[SRC_Y], rows[TGT_X], rows[TGT_Y], strict=True)
    probe.add(name, [p for sx, sy, tx, ty in ends for p in ((sx, sy), (tx, ty), None)], show_dots=False)
probe.add("Stations", [(x_view[0], y_view[0]), (x_view[1], y_view[1])], stroke=False)
probe_svg = probe.render(is_unicode=True)
off_x, off_y = (
    float(v) for v in re.search(r'translate\(([-\d.]+), ([-\d.]+)\)" class="plot overlay"', probe_svg).groups()
)
(c0x, c0y), (c1x, c1y) = [
    (float(cx) + off_x, float(cy) + off_y) for cx, cy in re.findall(r'cx="([-\d.]+)" cy="([-\d.]+)"', probe_svg)
]
plot_w, plot_h = (float(v) for v in re.findall(r'width="([\d.]+)" height="([\d.]+)" class="background"', probe_svg)[1])
plot_box = (off_x, off_y, off_x + plot_w, off_y + plot_h)
scale_x = (c1x - c0x) / (x_view[1] - x_view[0])
scale_y = (c1y - c0y) / (y_view[1] - y_view[0])


def to_px(x, y):
    return c0x + (x - x_view[0]) * scale_x, c0y + (y - y_view[0]) * scale_y


def to_data(px, py):
    return x_view[0] + (px - c0x) / scale_x, y_view[0] + (py - c0y) / scale_y


# pygal prints a label left-aligned, one label size right of and below its point, so a label point sits that far
# up and left of the text's start; its dot has no radius, the text is the mark
def label_point(cx, cy, text, tooltip):
    """A pygal value whose printed label is centred on the pixel (cx, cy)."""
    start_x = cx - CHAR_W * LABEL_FONT * len(text) / 2 - LABEL_FONT
    baseline = cy + 0.35 * LABEL_FONT - 4 * LABEL_FONT / 3
    return {"value": to_data(start_x, baseline), "label": text, "node": {"r": 0}, "formatter": lambda _: tooltip}


station_xy = {name: to_px(sx, sy) for name, (sx, sy) in stations.items()}
occupied = [(x - NODE_R, y - NODE_R, x + NODE_R, y + NODE_R) for x, y in station_xy.values()]


def box_overlaps(left, top, right, bottom):
    """How many placed boxes (nodes, labels, names) this box overlaps."""
    return sum(left < x2 and x1 < right and top < y2 and y1 < bottom for x1, y1, x2, y2 in occupied)


# Parallel services between the same station pair are offset perpendicular to the edge
pair_key = df[[SOURCE, TARGET]].map(str).apply(lambda r: tuple(sorted(r)), axis=1)
pair_total = pair_key.map(pair_key.value_counts())
pair_index = pair_key.groupby(pair_key).cumcount()

# Each route type is one pygal series: every route is a line from node border to node border plus a chevron at
# its destination, the pieces kept apart by None breaks
route_points = {prefix: [] for prefix in route_types}
segments, arrow_points, edge_labels = [], [], []
for i, route in df.iterrows():
    if pd.isna([route[SRC_X], route[SRC_Y], route[TGT_X], route[TGT_Y]]).any():
        continue  # a route missing an end's coordinates has no line to draw
    x1, y1 = to_px(route[SRC_X], route[SRC_Y])
    x2, y2 = to_px(route[TGT_X], route[TGT_Y])
    prefix = route_type[i]

    dx, dy = x2 - x1, y2 - y1
    length = (dx**2 + dy**2) ** 0.5 or 1.0
    ux, uy = dx / length, dy / length
    shift = (pair_index[i] - (pair_total[i] - 1) / 2) * OFFSET_STEP
    ox, oy = -uy * shift, ux * shift
    x1, y1 = x1 + ox + ux * (NODE_R + 6), y1 + oy + uy * (NODE_R + 6)
    x2, y2 = x2 + ox - ux * (NODE_R + 6), y2 + oy - uy * (NODE_R + 6)
    wings = [(x2 - ux * 34 + w * uy * 20, y2 - uy * 34 - w * ux * 20) for w in (-1, 1)]
    segments.append((x1, y1, x2, y2))
    arrow_points += [(x2 - ux * 34 * a, y2 - uy * 34 * a) for a in (0, 0.5, 1)] + wings
    route_points[prefix] += [to_data(x1, y1), to_data(x2, y2), None]
    route_points[prefix] += [to_data(*wings[0]), to_data(x2, y2), to_data(*wings[1]), None]

    text = f"{route[ROUTE_ID]} | {route[DEPARTURE]} → {route[ARRIVAL]}"
    edge_labels.append((x1, y1, x2, y2, prefix, text, f"{route[SOURCE]} → {route[TARGET]}"))


def segment_hits(left, top, right, bottom):
    """How many of 41 points along each route line fall in this box (6 px margin)."""
    return sum(
        left - 6 <= sx1 + (sx2 - sx1) * t / 40 <= right + 6 and top - 6 <= sy1 + (sy2 - sy1) * t / 40 <= bottom + 6
        for sx1, sy1, sx2, sy2 in segments
        for t in range(41)
    )


def conflict(left, top, right, bottom):
    """How badly a text box here collides with edges, arrowheads, other text, nodes and the plot border."""
    arrows = sum(left - 6 <= ax <= right + 6 and top - 6 <= ay <= bottom + 6 for ax, ay in arrow_points)
    outside = left < plot_box[0] or right > plot_box[2] or top < plot_box[1] or bottom > plot_box[3]
    return (
        segment_hits(left, top, right, bottom)
        + 100 * arrows
        + 1000 * box_overlaps(left, top, right, bottom)
        + 10000 * outside
    )


# Each route label rides beside its own edge, on whichever side and at whichever spot near the middle crosses
# the fewest lines, arrowheads and other text; it is printed in the route's series, so it shares its hover
for x1, y1, x2, y2, prefix, text, tooltip in edge_labels:
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 or 1.0
    nx, ny = (y2 - y1) / length, -(x2 - x1) / length
    box_w, box_h = CHAR_W * LABEL_FONT * len(text) + 12, LABEL_FONT + 8
    # The distance from the line to the box edge along the normal, so a box clears its line at any slope
    side = abs(nx) * box_w / 2 + abs(ny) * box_h / 2 + 16
    candidates = [
        (x1 + (x2 - x1) * t + nx * side * s, y1 + (y2 - y1) * t + ny * side * s)
        for t in (0.5, 0.4, 0.6, 0.32, 0.68)
        for s in (1, -1)
    ]
    boxes = [(px - box_w / 2, py - box_h / 2, px + box_w / 2, py + box_h / 2) for px, py in candidates]
    best = min(range(len(boxes)), key=lambda j: conflict(*boxes[j]))
    occupied.append(boxes[best])
    route_points[prefix] += [label_point(*candidates[best], text, f"{tooltip}, {text}"), None]

# Each station name goes on the side of its node (below, above, right, left) that its edges and labels leave free;
# where every side is taken, it goes to a free corner
station_values = []
for name, (x, y) in station_xy.items():
    station_values.append(
        {
            "value": to_data(x, y),
            "formatter": lambda _, n=name: f"{n}: {departures.get(n, 0)} departures, {arrivals.get(n, 0)} arrivals",
            "node": {"style": f"fill:{ELEVATED_BG};stroke:{INK};stroke-width:6;fill-opacity:1;stroke-opacity:1"},
        }
    )
    box_w, box_h = CHAR_W * LABEL_FONT * len(name) + 12, LABEL_FONT + 8
    candidates = [
        (x, y + NODE_R + 8 + box_h / 2),
        (x, y - NODE_R - 8 - box_h / 2),
        (x + NODE_R + 12 + box_w / 2, y),
        (x - NODE_R - 12 - box_w / 2, y),
    ]
    candidates += [
        (x + sx * (0.75 * NODE_R + box_w / 2), y + sy * (NODE_R + 16 + box_h / 2)) for sy in (-1, 1) for sx in (1, -1)
    ]
    scores = [conflict(px - box_w / 2, py - box_h / 2, px + box_w / 2, py + box_h / 2) for px, py in candidates]
    # A corner reads as less attached to its node than a side, so it wins only over a side that crosses more
    # than a few points of an edge
    scores[4:] = [score + 10 for score in scores[4:]]
    cx, cy = candidates[scores.index(min(scores))]
    occupied.append((cx - box_w / 2, cy - box_h / 2, cx + box_w / 2, cy + box_h / 2))
    station_values.append(label_point(cx, cy, name, name))

# pygal draws the data: one line series per route type, the stations as a dot series, and every label as
# pygal's own printed label
chart = pygal.XY(**chart_options)
for prefix, name in series_names.items():
    chart.add(name, route_points[prefix], dots_size=0, stroke_style={"linecap": "round", "linejoin": "round"})
chart.add("Stations", station_values, stroke=False, dots_size=NODE_R)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'>"
        "<title>network-transport-static - pygal - anyplot.ai</title></head>"
        f"<body style='margin:0;background:{PAGE_BG}'>{chart.render(is_unicode=True)}</body></html>"
    )
