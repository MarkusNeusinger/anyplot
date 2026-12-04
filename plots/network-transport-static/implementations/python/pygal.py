"""anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
WIDTH = 3200
HEIGHT = 1800
NODE_R = 38  # station circle radius in px
OFFSET_STEP = 30  # px between parallel services of one station pair
ARROW_LEN = 46  # arrowhead length in px
ARROW_HALF = 17  # arrowhead half width in px
LABEL_FS = 36  # station names and edge labels, px
NAME_FS = LABEL_FS
CHAR_W = 0.53  # average glyph width of the sans-serif face, in em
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
# Stations derived from the routes: unique names with their position, in first-seen order
stations = dict(
    zip(
        pd.concat([df[SOURCE], df[TARGET]]),
        zip(pd.concat([df[SRC_X], df[TGT_X]]), pd.concat([df[SRC_Y], df[TGT_Y]]), strict=True),
        strict=True,
    )
)
route_types = list(dict.fromkeys(df[ROUTE_ID].str.split().str[0]))
type_colors = [IMPRINT[i % len(IMPRINT)] for i in range(len(route_types))]

# Parallel services between the same station pair are offset perpendicular to the edge
pair_key = df.apply(lambda r: tuple(sorted([r[SOURCE], r[TARGET]])), axis=1)
pair_total = pair_key.map(pair_key.value_counts())
pair_index = pair_key.groupby(pair_key).cumcount()


def clashes(cx, cy, half_w, half_h, rects, segments, nodes):
    """How many marks a text box centred at (cx, cy) would touch: boxes, edge segments, station circles."""
    count = sum(abs(cx - rx) < half_w + rw and abs(cy - ry) < half_h + rh for rx, ry, rw, rh in rects)
    for (ax, ay), (bx, by) in segments:
        steps = min(max(int(((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 / 15), 1), 400)
        count += any(
            abs(ax + (bx - ax) * k / steps - cx) < half_w + 6 and abs(ay + (by - ay) * k / steps - cy) < half_h + 6
            for k in range(steps + 1)
        )
    count += sum(abs(cx - nx) < half_w + NODE_R + 6 and abs(cy - ny) < half_h + NODE_R + 6 for nx, ny in nodes)
    return count


x_lo, x_hi = df[[SRC_X, TGT_X]].min().min() - 0.17, df[[SRC_X, TGT_X]].max().max() + 0.15
y_lo, y_hi = df[[SRC_Y, TGT_Y]].min().min() - 0.07, df[[SRC_Y, TGT_Y]].max().max() + 0.09

# Pixels per data unit: pygal lays the plot area out itself, so measure it with a first pass
px_x, px_y = 3000.0, 1500.0
for _ in range(2):
    # pygal breaks no line inside a series, so every shaft and arrowhead is a series of its own.
    # A series without a title stays out of the legend; the first shaft of a route type carries its entry.
    parts = []  # (title, values, color, stroke, dots_size, stroke_style)

    def to_data(px, py, scale_x=px_x, scale_y=px_y):
        return px / scale_x, -py / scale_y

    # Station geometry in px: x grows right, y grows down
    pos = {name: (x * px_x, y * px_y) for name, (x, y) in stations.items()}

    # Edge geometry: shaft end points, arrowhead corners and the label's midpoint and normal
    edges = []
    for i, route in df.iterrows():
        (x1, y1), (x2, y2) = pos[route[SOURCE]], pos[route[TARGET]]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        shift = (pair_index[i] - (pair_total[i] - 1) / 2) * OFFSET_STEP
        start = (x1 - uy * shift + ux * (NODE_R + 4), y1 + ux * shift + uy * (NODE_R + 4))
        end = (x2 - uy * shift - ux * (NODE_R + 4), y2 + ux * shift - uy * (NODE_R + 4))
        base = (end[0] - ux * ARROW_LEN, end[1] - uy * ARROW_LEN)
        wing_a = (base[0] - uy * ARROW_HALF, base[1] + ux * ARROW_HALF)
        wing_b = (base[0] + uy * ARROW_HALF, base[1] - ux * ARROW_HALF)
        edges.append((route, start, end, base, [wing_a, end, wing_b, wing_a], (ux, uy)))
    segments = [(start, end) for _, start, end, _, _, _ in edges]
    segments += [(a, b) for _, _, _, _, head, _ in edges for a, b in zip(head, head[1:], strict=False)]
    nodes = list(pos.values())

    # Station names: the side (above, below, left, right) farthest from every edge leaving the station
    station_points = []
    rects = []
    for name, (px, py) in pos.items():
        name_w = len(name) * CHAR_W * NAME_FS
        leaving = []
        for _, route in df[(df[SOURCE] == name) | (df[TARGET] == name)].iterrows():
            other = route[TARGET] if route[SOURCE] == name else route[SOURCE]
            leaving.append((pos[other][0] - px, pos[other][1] - py))
        candidates = {
            (0, -1): (0, -(NODE_R + NAME_FS * 0.9 + 8)),
            (0, 1): (0, NODE_R + NAME_FS * 0.9 + 8),
            (-1, 0): (-(NODE_R + 28 + name_w / 2), 0),
            (1, 0): (NODE_R + 28 + name_w / 2, 0),
            (1, -1): (NODE_R * 0.7 + 14 + name_w / 2, -(NODE_R * 0.7 + NAME_FS * 0.7 + 8)),
            (-1, -1): (-(NODE_R * 0.7 + 14 + name_w / 2), -(NODE_R * 0.7 + NAME_FS * 0.7 + 8)),
            (1, 1): (NODE_R * 0.7 + 14 + name_w / 2, NODE_R * 0.7 + NAME_FS * 0.7 + 8),
            (-1, 1): (-(NODE_R * 0.7 + 14 + name_w / 2), NODE_R * 0.7 + NAME_FS * 0.7 + 8),
        }
        half_w, half_h = name_w / 2, NAME_FS / 2 + 4
        best = min(
            candidates,
            key=lambda d, leaving=leaving: (
                clashes(px + candidates[d][0], py + candidates[d][1], half_w, half_h, rects, segments, nodes[:0]),
                max(
                    (d[0] * dx + d[1] * dy) / ((dx**2 + dy**2) ** 0.5 * (d[0] ** 2 + d[1] ** 2) ** 0.5)
                    for dx, dy in leaving
                ),
            ),
        )
        off_x, off_y = candidates[best]
        rects.append((px + off_x, py + off_y, name_w / 2, NAME_FS / 2 + 4))
        station_points.append({"value": to_data(px, py), "node": {"r": NODE_R}})
        station_points.append(
            {"value": to_data(px + off_x - LABEL_FS, py + off_y - LABEL_FS), "label": name, "node": {"r": 0}}
        )

    # Edge labels: beside the edge, at the position and side that touch the fewest marks
    edge_labels = []
    seen_types = set()
    line_style = {"width": 5, "linecap": "round", "linejoin": "round"}
    for route, start, end, base, head, (ux, uy) in edges:
        text = f"{route[ROUTE_ID]} | {route[DEPARTURE]} → {route[ARRIVAL]}"
        half_w, half_h = len(text) * CHAR_W * LABEL_FS / 2, LABEL_FS / 2 + 4
        nx, ny = (-uy, ux)
        clear = half_w * abs(nx) + half_h * abs(ny) + 12
        options = [
            (
                start[0] + (end[0] - start[0]) * t + nx * side * clear * reach,
                start[1] + (end[1] - start[1]) * t + ny * side * clear * reach,
            )
            for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8)
            for side in (1, -1)
            for reach in (1.0, 1.5, 2.2)
        ]
        own = [seg for seg in segments if seg != (start, end)]
        cx, cy = min(options, key=lambda c: clashes(c[0], c[1], half_w, half_h, rects, own, nodes))
        rects.append((cx, cy, half_w, half_h))
        edge_labels.append({"value": to_data(cx - LABEL_FS, cy - LABEL_FS), "label": text})

        prefix = route[ROUTE_ID].split()[0]
        color = type_colors[route_types.index(prefix)]
        title = None
        if prefix not in seen_types:
            seen_types.add(prefix)
            title = f"{prefix} - {ROUTE_TYPES.get(prefix, prefix)}"
        parts.append((title, [to_data(*start), to_data(*base)], color, True, 0, line_style))
        parts.append((None, [to_data(*p) for p in head], color, True, 0, line_style))

    parts.append((None, edge_labels, INK, False, 0, None))
    parts.append(("Station", station_points, IMPRINT[0], False, NODE_R, None))

    chart = pygal.XY(
        width=WIDTH,
        height=HEIGHT,
        style=Style(
            background=PAGE_BG,
            plot_background=PAGE_BG,
            foreground=INK,
            foreground_strong=INK,
            foreground_subtle=INK_SOFT,
            font_family="sans-serif",
            title_font_size=58,
            legend_font_size=40,
            value_label_font_size=LABEL_FS,
            value_font_size=LABEL_FS,
            label_font_size=LABEL_FS,
            major_label_font_size=LABEL_FS,
            opacity="1",
            opacity_hover="1",
            stroke_width=5,
            colors=tuple(p[2] for p in parts),
            value_colors=(INK,) * len(parts),
        ),
        title="Regional Rail Network · network-transport-static · python · pygal · anyplot.ai",
        show_x_labels=False,
        show_y_labels=False,
        show_x_guides=False,
        show_y_guides=False,
        xrange=(x_lo, x_hi),
        range=(-y_hi, -y_lo),
        print_labels=True,
        stroke=True,
        legend_box_size=34,
        truncate_legend=-1,
        margin=30,
        css=[
            "file://style.css",
            "file://graph.css",
            f"inline:.dot {{ stroke: {INK}; stroke-width: 4px; }} .text-overlay text.label {{ text-anchor: middle; }}",
        ],
    )
    for title, values, _, stroke, dots_size, stroke_style in parts:
        chart.add(title, values, stroke=stroke, dots_size=dots_size, stroke_style=stroke_style)

    chart.setup()
    px_x = (chart.view.x(x_hi) - chart.view.x(x_lo)) / (x_hi - x_lo)
    px_y = abs(chart.view.y(-y_hi) - chart.view.y(-y_lo)) / (y_hi - y_lo)
    chart.teardown()

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
chart.render_to_png(f"plot-{THEME}.png")
