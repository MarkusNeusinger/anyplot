"""anyplot.ai
chord-basic: Basic Chord Diagram
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import math
import os
import re

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series ALWAYS #009E73, then canonical order.
# Theme-independent so each stop keeps its identity across light/dark.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Square canvas — hard rule for symmetric circular plots (prompts/library/pygal.md)
W = H = 2400

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
VALUE = "Flow (thousand trips / year)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
# Scooter trips between 6 stops; each row is one directed flow, both directions appear.
names = ["Old Mill", "Riverside", "Hilltop", "Town Hall", "Seafront", "Fairground"]
edges = [
    (0, 1, 8),
    (0, 2, 25),
    (0, 3, 12),
    (0, 4, 5),
    (0, 5, 3),
    (1, 0, 6),
    (1, 2, 20),
    (1, 3, 35),
    (1, 4, 8),
    (1, 5, 18),
    (2, 0, 4),
    (2, 1, 12),
    (2, 3, 22),
    (2, 4, 15),
    (2, 5, 10),
    (3, 0, 2),
    (3, 1, 10),
    (3, 2, 18),
    (3, 4, 14),
    (3, 5, 6),
    (4, 0, 3),
    (4, 1, 7),
    (4, 2, 28),
    (4, 3, 20),
    (4, 5, 4),
    (5, 0, 2),
    (5, 1, 15),
    (5, 2, 12),
    (5, 3, 8),
    (5, 4, 3),
]
df = pd.DataFrame(
    {SOURCE: [names[s] for s, _, _ in edges], TARGET: [names[t] for _, t, _ in edges], VALUE: [v for _, _, v in edges]}
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[VALUE])
stops = list(dict.fromkeys([*df[SOURCE], *df[TARGET]]))
n = len(stops)
index_of = {name: i for i, name in enumerate(stops)}
node_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n)]  # more than 8 nodes cycle the palette
flows = [(index_of[s], index_of[t], v) for s, t, v in zip(df[SOURCE], df[TARGET], df[VALUE], strict=True)]

# Arc allocation proportional to total flow (in + out) per stop
totals = [0] * n
for s, t, v in flows:
    totals[s] += v
    totals[t] += v
grand_total = sum(totals)

# Style — pygal carries every theme token; sizes are native source pixels.
# Series order: one chord series per stop, then one arc series per stop.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=[*node_colors, *node_colors],
    opacity="0.6",
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    legend_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=66,
    legend_font_size=44,
    stroke_width=0,
)

# Arcs stay opaque; chords keep a translucent fill.
opaque = "".join(f".serie-{k} .line{{fill-opacity:1 !important}}" for k in range(n, 2 * n))
chart_kwargs = {
    "width": W,
    "height": H,
    "style": custom_style,
    "title": "chord-basic · python · pygal · anyplot.ai",
    "show_legend": True,
    "legend_at_bottom": True,
    "legend_at_bottom_columns": n,
    "legend_box_size": 40,
    "show_x_labels": False,
    "show_y_labels": False,
    "show_x_guides": False,
    "show_y_guides": False,
    "dots_size": 0,
    "margin": 40,
    "allow_interruptions": True,
    "css": ["file://style.css", "file://graph.css", f"inline:{opaque}"],
}

# Dry render: pygal lays out title and legend, and the plot area it leaves is the
# pixel box (PW x PH) in which the diagram is drawn (1 data unit = 1 pixel).
probe = pygal.XY(**chart_kwargs)
probe.add("probe", [(0, 0), (1, 1)])
probe_svg = probe.render().decode("utf-8")
plot_box = re.search(
    r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot">\s*<rect[^>]*width="([\d.]+)" height="([\d.]+)"',
    probe_svg,
)
ox, oy, PW, PH = (float(g) for g in plot_box.groups())

cx, cy = PW / 2, PH / 2
r_label = min(PH / 2 - 20, PW / 2 - 340)  # leave room for the widest side labels
r_outer = r_label - 80  # colored band outer edge
band = r_outer * 0.075  # band thickness
r_inner = r_outer - band  # chords attach to the inner edge

# Arc spans (clockwise from top), proportional to each stop's total flow
gap = 0.045  # radians of whitespace between arcs
available = 2 * math.pi - gap * n
spans = [available * totals[i] / grand_total for i in range(n)]
arc_start = []
angle = math.pi / 2  # start at the top
for i in range(n):
    arc_start.append(angle)
    angle -= spans[i] + gap


def arc_pts(radius, a0, a1, steps=40):
    """Points of a circular arc from angle a0 to a1 (y axis pointing up)."""
    return [
        (cx + radius * math.cos(a0 + (a1 - a0) * k / steps), cy + radius * math.sin(a0 + (a1 - a0) * k / steps))
        for k in range(steps + 1)
    ]


def bezier(p0, p1, p2, steps=40):
    """Quadratic Bezier from p0 to p2 with control point p1."""
    return [
        (
            (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t**2 * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t**2 * p2[1],
        )
        for t in (k / steps for k in range(steps + 1))
    ]


def tip_points(points, tip):
    """Attach an invisible hover dot carrying the tooltip text to every point of a shape."""
    return [{"value": pt, "label": tip, "node": {"r": 22, "opacity": 0}} for pt in points]


# Chords: untwisted bands, width proportional to flow, one series per source stop.
chord_shapes = [[] for _ in range(n)]
arc_pos = list(arc_start)
max_val = max(v for _, _, v in flows)
for s, t, v in flows:
    s_a1, s_a2 = arc_pos[s], arc_pos[s] - spans[s] * v / totals[s]
    t_a1, t_a2 = arc_pos[t], arc_pos[t] - spans[t] * v / totals[t]
    arc_pos[s], arc_pos[t] = s_a2, t_a2

    s1, s2 = arc_pts(r_inner, s_a1, s_a1)[0], arc_pts(r_inner, s_a2, s_a2)[0]
    t1, t2 = arc_pts(r_inner, t_a1, t_a1)[0], arc_pts(r_inner, t_a2, t_a2)[0]
    # Each control point is inset toward, but short of, the hub: thick corridors
    # dive deep to the center, thin ones stay shallow.
    depth = 0.55 + 0.35 * (v / max_val)
    c1 = ((s2[0] + t1[0]) / 2, (s2[1] + t1[1]) / 2)
    c2 = ((t2[0] + s1[0]) / 2, (t2[1] + s1[1]) / 2)
    q1 = (c1[0] + depth * (cx - c1[0]), c1[1] + depth * (cy - c1[1]))
    q2 = (c2[0] + depth * (cx - c2[0]), c2[1] + depth * (cy - c2[1]))
    outline = (
        arc_pts(r_inner, s_a1, s_a2, 12) + bezier(s2, q1, t1) + arc_pts(r_inner, t_a1, t_a2, 12) + bezier(t2, q2, s1)
    )
    outline.append(outline[0])
    tip = f"{stops[s]} → {stops[t]}: {v:g} thousand trips / year"
    chord_shapes[s] += [*tip_points(outline, tip), {"value": (None, None)}]

# Node arcs: filled annular sectors on the perimeter, one per stop
arc_shapes = []
for i in range(n):
    a0, a1 = arc_start[i], arc_start[i] - spans[i]
    sector = arc_pts(r_outer, a0, a1) + arc_pts(r_inner, a1, a0)
    sector.append(sector[0])
    arc_shapes.append(tip_points(sector, f"{stops[i]}: {totals[i]:g} thousand trips / year in total"))

chart = pygal.XY(xrange=(0, PW), range=(0, PH), **chart_kwargs)
# pygal fills a line down to the axis; a closed shape needs no extra baseline points.
chart._fill = lambda values: values
# The legend names the stops once, not the 2n + 1 series that draw them.
chart._legends = stops

for i, name in enumerate(stops):
    chart.add(name, chord_shapes[i][:-1], fill=True, show_dots=True, formatter=lambda _: "")
for i, name in enumerate(stops):
    chart.add(f"{name} arc", arc_shapes[i], fill=True, show_dots=True, formatter=lambda _: "")

# Entity labels just outside their arc, colored for identity (a small extra on pygal's SVG)
labels = []
for i, name in enumerate(stops):
    mid = arc_start[i] - spans[i] / 2
    lx, ly = cx + (r_outer + 46) * math.cos(mid), cy + (r_outer + 46) * math.sin(mid)
    deg = math.degrees(mid) % 360
    if deg <= 80 or deg >= 280:
        anchor = "start"
    elif 100 <= deg <= 260:
        anchor = "end"
    else:
        anchor = "middle"
    labels.append((lx, ly, anchor, name, node_colors[i]))

svg = chart.render().decode("utf-8")

# Place the labels in the plot area's pixel frame (origin: plot top-left, y down)
label_svg = "".join(
    f'<text x="{ox + lx:.1f}" y="{oy + (PH - ly):.1f}" fill="{color}" font-size="56" font-weight="bold" '
    f'text-anchor="{anchor}" dominant-baseline="central" '
    f'font-family="DejaVu Sans, Helvetica, Arial, sans-serif">{name}</text>'
    for lx, ly, anchor, name, color in labels
)
svg = svg.replace("</svg>", f"<g>{label_svg}</g></svg>")

with open(f"plot-{THEME}.svg", "w") as f:
    f.write(svg)

cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=W, output_height=H)

# Interactive HTML: the composed SVG, so it matches the PNG exactly
with open(f"plot-{THEME}.html", "w") as f:
    f.write(
        '<!DOCTYPE html>\n<html>\n<head>\n<meta charset="utf-8">\n'
        "<title>chord-basic · python · pygal · anyplot.ai</title>\n"
        f"<style>body{{margin:0;background:{PAGE_BG}}}"
        "svg{width:100%;height:auto;display:block}</style>\n</head>\n<body>\n"
        f"{svg}\n</body>\n</html>"
    )
