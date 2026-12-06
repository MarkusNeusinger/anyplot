""" anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import cairosvg
import pandas as pd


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
FRAME_LEFT = 240
FRAME_RIGHT = WIDTH - 240
FRAME_TOP = 270
FRAME_BOTTOM = HEIGHT - 150
TITLE_BAND = 160
ROUTE_TYPES = {"RE": "Regional Express", "EX": "Express", "LO": "Local"}
EDGE_FONT = 38
NAME_FONT = 40
LEGEND_FONT = 40
CHAR_W = 0.64  # average glyph width of the sans-serif labels, as a share of the font size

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
NODE_R = 38
OFFSET_STEP = 30

# Stations derived from the routes: unique names with their position, in first-seen order;
# a row without the station's coordinates places nothing
stations = {
    name: (x, y)
    for name, x, y in zip(
        pd.concat([df[SOURCE], df[TARGET]]),
        pd.concat([df[SRC_X], df[TGT_X]]),
        pd.concat([df[SRC_Y], df[TGT_Y]]),
        strict=True,
    )
    if pd.notna(x) and pd.notna(y)
}

# The coordinate frame spans the stations' own extent, so the network fills the canvas below the title
xs = [x for x, _ in stations.values()]
ys = [y for _, y in stations.values()]
x_lo, x_span = min(xs), (max(xs) - min(xs)) or 1.0
y_lo, y_span = min(ys), (max(ys) - min(ys)) or 1.0


def to_svg(x_data, y_data):
    return (
        FRAME_LEFT + (x_data - x_lo) / x_span * (FRAME_RIGHT - FRAME_LEFT),
        FRAME_TOP + (y_data - y_lo) / y_span * (FRAME_BOTTOM - FRAME_TOP),
    )


# Route type colors: Imprint positions in order, one per type found in the data
route_types = list(dict.fromkeys(df[ROUTE_ID].str.split().str[0]))
route_colors = {t: IMPRINT[i % len(IMPRINT)] for i, t in enumerate(route_types)}


def esc(text):
    """Text made safe for SVG content and attribute values."""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def el(tag, attrs, inner=""):
    """One SVG element as text; attribute values are escaped, inner content is passed through."""
    attr_text = " ".join(f'{key}="{esc(value)}"' for key, value in attrs.items())
    return f"<{tag} {attr_text}>{inner}</{tag}>"


markers = "".join(
    el(
        "marker",
        {
            "id": f"arrow-{prefix}",
            "markerWidth": 10,
            "markerHeight": 10,
            "refX": 8,
            "refY": 4,
            "orient": "auto",
            "markerUnits": "strokeWidth",
        },
        el("path", {"d": "M0,0 L0,8 L10,4 z", "fill": color}),
    )
    for prefix, color in route_colors.items()
)
header = [
    el("defs", {}, markers),
    el("rect", {"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT, "fill": PAGE_BG}),
    el(
        "text",
        {
            "x": WIDTH / 2,
            "y": 78,
            "text-anchor": "middle",
            "fill": INK,
            "font-size": 60,
            "font-family": "sans-serif",
            "font-weight": "bold",
        },
        "network-transport-static · python · pygal · anyplot.ai",
    ),
    el(
        "text",
        {
            "x": WIDTH / 2,
            "y": 135,
            "text-anchor": "middle",
            "fill": INK_SOFT,
            "font-size": 40,
            "font-family": "sans-serif",
        },
        "Regional Rail Network - Morning Schedule",
    ),
]

# Legend box, bottom right; its rectangle is kept clear of the station names
legend_w, legend_h = 640, 80 + 60 * len(route_types)
legend_x = WIDTH - 60 - legend_w
legend_y = HEIGHT - 40 - legend_h
occupied = [(legend_x, legend_y, legend_x + legend_w, legend_y + legend_h)]

edge_parts, label_parts, node_parts = [], [], []
segments, arrow_points, edge_labels = [], [], []
station_xy = {name: to_svg(sx, sy) for name, (sx, sy) in stations.items()}
occupied += [(x - NODE_R, y - NODE_R, x + NODE_R, y + NODE_R) for x, y in station_xy.values()]


def box_overlaps(left, top, right, bottom):
    """How many placed boxes (legend, nodes, labels, name pills) this box overlaps."""
    return sum(left < x2 and x1 < right and top < y2 and y1 < bottom for x1, y1, x2, y2 in occupied)


# Parallel services between the same station pair are offset perpendicular to the edge
pair_key = df[[SOURCE, TARGET]].map(str).apply(lambda r: tuple(sorted(r)), axis=1)
pair_total = pair_key.map(pair_key.value_counts())
pair_index = pair_key.groupby(pair_key).cumcount()

for i, route in df.iterrows():
    if pd.isna([route[SRC_X], route[SRC_Y], route[TGT_X], route[TGT_Y]]).any():
        continue  # a route missing an end's coordinates has no line to draw
    x1, y1 = to_svg(route[SRC_X], route[SRC_Y])
    x2, y2 = to_svg(route[TGT_X], route[TGT_Y])
    prefix = route[ROUTE_ID].split()[0]
    color = route_colors[prefix]

    dx, dy = x2 - x1, y2 - y1
    length = (dx**2 + dy**2) ** 0.5 or 1.0
    ux, uy = dx / length, dy / length
    shift = (pair_index[i] - (pair_total[i] - 1) / 2) * OFFSET_STEP
    ox, oy = -uy * shift, ux * shift
    x1, y1 = x1 + ox + ux * NODE_R, y1 + oy + uy * NODE_R
    x2, y2 = x2 + ox - ux * NODE_R, y2 + oy - uy * NODE_R
    segments.append((x1, y1, x2, y2))
    # The arrowhead (50 px long, 40 px wide at its base, tip 10 px past the line end) as a grid of
    # points, so a name pill can steer clear of it
    arrow_points += [
        (x2 + ux * (10 - 50 * a) - uy * 20 * a * w, y2 + uy * (10 - 50 * a) + ux * 20 * a * w)
        for a in (0, 0.25, 0.5, 0.75, 1)
        for w in (-1, -0.5, 0, 0.5, 1)
    ]

    times = f"{route[DEPARTURE]} → {route[ARRIVAL]}"
    label_text = f"{route[ROUTE_ID]} | {times}"
    edge_labels.append((x1, y1, x2, y2, color, str(route[ROUTE_ID]), times))
    edge_parts.append(
        el(
            "line",
            {
                "x1": f"{x1:.1f}",
                "y1": f"{y1:.1f}",
                "x2": f"{x2:.1f}",
                "y2": f"{y2:.1f}",
                "stroke": color,
                "stroke-width": 5,
                "stroke-opacity": 0.85,
                "marker-end": f"url(#arrow-{prefix})",
            },
            el("title", {}, esc(f"{route[SOURCE]} → {route[TARGET]}, {label_text}")),
        )
    )


def segment_hits(left, top, right, bottom, skip=None):
    """How many of 41 points along each route line, except the line at index skip, fall in this box (6 px margin)."""
    return sum(
        left - 6 <= sx1 + (sx2 - sx1) * t / 40 <= right + 6 and top - 6 <= sy1 + (sy2 - sy1) * t / 40 <= bottom + 6
        for k, (sx1, sy1, sx2, sy2) in enumerate(segments)
        if k != skip
        for t in range(41)
    )


# Each label sits on its own edge at the first free spot near the middle, in one line, or in two lines (route
# over times) where one line is longer than the free stretch of a short edge; on an edge too short or too crowded
# for either, it rides beside the line instead, far enough out to clear the end nodes. A spot on another route's
# line counts against it, so a label never covers a neighbouring edge when a clear spot exists.
LINE_PITCH = 1.25 * EDGE_FONT
for k, (x1, y1, x2, y2, color, route_id, times) in enumerate(edge_labels):
    one_line, two_lines = [f"{route_id} | {times}"], [route_id, times]
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 or 1.0
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    nx, ny = (uy, -ux) if ux >= 0 else (-uy, ux)
    ts = (0.46, 0.36, 0.56, 0.28, 0.64)
    best = None
    for s, lines in [(0, one_line), (0, two_lines), (-1, one_line), (1, one_line)]:
        box_w = CHAR_W * EDGE_FONT * max(len(line) for line in lines) + 32
        box_h = (len(lines) - 1) * LINE_PITCH + EDGE_FONT + 20
        side = box_h / 2 + NODE_R + 6
        for t in ts:
            px, py = x1 + (x2 - x1) * t + nx * side * s, y1 + (y2 - y1) * t + ny * side * s
            box = (px - box_w / 2, py - box_h / 2, px + box_w / 2, py + box_h / 2)
            score = 1000 * box_overlaps(*box) + segment_hits(*box, skip=k)
            if best is None or score < best[0]:
                best = (score, px, py, box_w, box_h, lines)
    _, mid_x, mid_y, box_w, box_h, lines = best
    occupied.append((mid_x - box_w / 2, mid_y - box_h / 2, mid_x + box_w / 2, mid_y + box_h / 2))
    label_parts.append(
        el(
            "rect",
            {
                "x": f"{mid_x - box_w / 2:.1f}",
                "y": f"{mid_y - box_h / 2:.1f}",
                "width": f"{box_w:.1f}",
                "height": f"{box_h:.1f}",
                "fill": ELEVATED_BG,
                "fill-opacity": 0.96,
                "rx": 9,
                "stroke": color,
                "stroke-width": 2.5,
                "stroke-opacity": 0.8,
            },
        )
        + "".join(
            el(
                "text",
                {
                    "x": f"{mid_x:.1f}",
                    "y": f"{mid_y + (j - (len(lines) - 1) / 2) * LINE_PITCH + EDGE_FONT * 0.35:.1f}",
                    "text-anchor": "middle",
                    "fill": INK,
                    "font-size": EDGE_FONT,
                    "font-family": "sans-serif",
                    "font-weight": 600,
                },
                esc(line),
            )
            for j, line in enumerate(lines)
        )
    )


def pill_conflict(left, top, right, bottom):
    """How badly a name pill at this box collides with edges, labels, nodes, legend and the canvas border."""
    hits = segment_hits(left, top, right, bottom)
    arrows = sum(left - 6 <= ax <= right + 6 and top - 6 <= ay <= bottom + 6 for ax, ay in arrow_points)
    boxes = box_overlaps(left, top, right, bottom)
    outside = left < 20 or right > WIDTH - 20 or top < TITLE_BAND or bottom > HEIGHT - 20
    return hits + 100 * arrows + 1000 * boxes + 10000 * outside


# Each station name goes on the side of its node (below, above, right, left) that its edges and labels leave free;
# where every side is taken, it goes to a free corner, set a little apart so it clears the edges that enter the
# node from above or below
for name, (x, y) in station_xy.items():
    node_parts.append(
        el(
            "circle",
            {"cx": f"{x:.1f}", "cy": f"{y:.1f}", "r": NODE_R, "fill": IMPRINT[0], "stroke": INK, "stroke-width": 4},
            el("title", {}, esc(name)),
        )
    )

    box_w, box_h = CHAR_W * NAME_FONT * len(name) + 36, NAME_FONT + 20
    candidates = [
        (x, y + NODE_R + 10 + box_h / 2),
        (x, y - NODE_R - 10 - box_h / 2),
        (x + NODE_R + 14 + box_w / 2, y),
        (x - NODE_R - 14 - box_w / 2, y),
    ]
    candidates += [
        (x + sx * (0.75 * NODE_R + box_w / 2), y + sy * (NODE_R + 30 + box_h / 2)) for sy in (-1, 1) for sx in (1, -1)
    ]
    scores = [pill_conflict(px - box_w / 2, py - box_h / 2, px + box_w / 2, py + box_h / 2) for px, py in candidates]
    # A corner reads as less attached to its node than a side, so it wins only over a side that crosses more
    # than a few points of an edge
    scores[4:] = [score + 10 for score in scores[4:]]
    cx, cy = candidates[scores.index(min(scores))]
    occupied.append((cx - box_w / 2, cy - box_h / 2, cx + box_w / 2, cy + box_h / 2))
    node_parts.append(
        el(
            "rect",
            {
                "x": f"{cx - box_w / 2:.1f}",
                "y": f"{cy - box_h / 2:.1f}",
                "width": f"{box_w:.1f}",
                "height": f"{box_h:.1f}",
                "fill": ELEVATED_BG,
                "fill-opacity": 0.96,
                "rx": 9,
                "stroke": INK_MUTED,
                "stroke-width": 2,
                "stroke-opacity": 0.6,
            },
        )
        + el(
            "text",
            {
                "x": f"{cx:.1f}",
                "y": f"{cy + NAME_FONT * 0.35:.1f}",
                "text-anchor": "middle",
                "fill": INK,
                "font-size": NAME_FONT,
                "font-family": "sans-serif",
                "font-weight": 600,
            },
            esc(name),
        )
    )

# Legend
legend_parts = [
    el(
        "rect",
        {
            "x": legend_x,
            "y": legend_y,
            "width": legend_w,
            "height": legend_h,
            "fill": ELEVATED_BG,
            "fill-opacity": 0.96,
            "stroke": INK_MUTED,
            "stroke-width": 2,
            "stroke-opacity": 0.6,
            "rx": 12,
        },
    ),
    el(
        "text",
        {
            "x": legend_x + 32,
            "y": legend_y + 56,
            "fill": INK,
            "font-size": 44,
            "font-family": "sans-serif",
            "font-weight": "bold",
        },
        "Route types",
    ),
]
for i, prefix in enumerate(route_types):
    ly = legend_y + 112 + i * 60
    color = route_colors[prefix]
    legend_parts += [
        el("line", {"x1": legend_x + 32, "y1": ly, "x2": legend_x + 92, "y2": ly, "stroke": color, "stroke-width": 6}),
        el(
            "polygon",
            {"points": f"{legend_x + 92},{ly - 12} {legend_x + 92},{ly + 12} {legend_x + 118},{ly}", "fill": color},
        ),
        el(
            "text",
            {
                "x": legend_x + 140,
                "y": ly + 14,
                "fill": INK_SOFT,
                "font-size": LEGEND_FONT,
                "font-family": "sans-serif",
            },
            esc(f"{prefix} - {ROUTE_TYPES.get(prefix, prefix)}"),
        ),
    ]

groups = [
    el("g", {"class": "routes"}, "".join(edge_parts)),
    el("g", {"class": "route-labels"}, "".join(label_parts)),
    el("g", {"class": "stations"}, "".join(node_parts)),
    el("g", {"class": "legend"}, "".join(legend_parts)),
]
svg_output = el(
    "svg",
    {
        "xmlns": "http://www.w3.org/2000/svg",
        "width": WIDTH,
        "height": HEIGHT,
        "viewBox": f"0 0 {WIDTH} {HEIGHT}",
        "style": f"background-color: {PAGE_BG};",
    },
    "".join(header + groups),
)

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>network-transport-static - pygal - anyplot.ai</title>
    <style>
        body {{ margin: 0; padding: 20px; background: {PAGE_BG}; font-family: sans-serif; }}
        .container {{ max-width: 100%; overflow: auto; }}
        svg {{ display: block; margin: 0 auto; max-width: 100%; height: auto; }}
    </style>
</head>
<body>
    <div class="container">
        {svg_output}
    </div>
</body>
</html>"""

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)

cairosvg.svg2png(
    bytestring=svg_output.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=WIDTH, output_height=HEIGHT
)
