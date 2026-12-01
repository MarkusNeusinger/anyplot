"""anyplot.ai
chord-basic: Basic Chord Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import math
import os
import re

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series ALWAYS #009E73, then canonical order.
# Theme-independent so each continent keeps its identity across light/dark.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Square canvas — hard rule for symmetric circular plots (prompts/library/pygal.md)
W = H = 2400
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"
TITLE = "chord-basic · python · pygal · anyplot.ai"
LABEL_SIZE = 56
MARGIN = 40

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
VALUE = "Flow (thousand people / year)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
# Migration flows between 6 continents; each row is one directed flow, both directions appear.
names = ["Africa", "Asia", "Europe", "N. America", "S. America", "Oceania"]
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
continents = list(dict.fromkeys([*df[SOURCE], *df[TARGET]]))
n = len(continents)
index_of = {name: i for i, name in enumerate(continents)}
node_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n)]  # more than 8 nodes cycle the palette
flows = [(index_of[s], index_of[t], v) for s, t, v in zip(df[SOURCE], df[TARGET], df[VALUE], strict=True)]
max_val = max(v for _, _, v in flows)

# Arc allocation proportional to total flow (in + out) per continent
totals = [0] * n
for s, t, v in flows:
    totals[s] += v
    totals[t] += v
grand_total = sum(totals)


def with_alpha(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha:.2f})"


def make_chart(style, half_w, half_h, extra_css=""):
    # The XY plane is the plot area in pixels (1 unit = 1 px, origin at its center), so stroke
    # widths are real pixels and a ribbon's width can be proportional to its flow.
    return pygal.XY(
        width=W,
        height=H,
        style=style,
        title=TITLE,
        show_legend=False,
        show_x_labels=False,
        show_y_labels=False,
        show_x_guides=False,
        show_y_guides=False,
        margin=MARGIN,
        xrange=(-half_w, half_w),
        range=(-half_h, half_h),
        print_labels=True,
        css=[
            "file://style.css",
            "file://graph.css",
            "inline:.dots circle {fill-opacity: 0 !important; stroke-opacity: 0 !important;}",
            f"inline:{extra_css}",
        ],
    )


# Pass 1 reads the plot area pygal leaves under the title; pass 2 draws on it.
probe = make_chart(Style(title_font_size=66), 1, 1)
probe.add("probe", [(0, 0)])
rects = re.findall(
    r'<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)" class="background" />', probe.render().decode()
)
plot_w, plot_h = (float(v) for v in rects[-1])

# Ring geometry: the ring fits the plot area with room for the side labels
r_outer = min(plot_w / 2 - 440, plot_h / 2 - 150)
band = r_outer * 0.075
r_inner = r_outer - band
r_mid = r_outer - band / 2

# Arc spans (clockwise from the top), proportional to each continent's total flow
gap = 0.045  # radians of whitespace between arcs
rad_per_unit = (2 * math.pi - gap * n) / grand_total
arc_start = []
angle = math.pi / 2
for i in range(n):
    arc_start.append(angle)
    angle -= rad_per_unit * totals[i] + gap

# Ribbons first (drawn below), then the arcs, then the labels ride on the arc series
ribbon_series = []
arc_pos = list(arc_start)
for s, t, v in flows:
    # Each end takes its slot of the arc; the ribbon runs from slot center to slot center
    ext = rad_per_unit * v
    s_ang, t_ang = arc_pos[s] - ext / 2, arc_pos[t] - ext / 2
    arc_pos[s] -= ext
    arc_pos[t] -= ext
    sx, sy = r_inner * math.cos(s_ang), r_inner * math.sin(s_ang)
    tx, ty = r_inner * math.cos(t_ang), r_inner * math.sin(t_ang)
    # Quadratic Bezier whose control point dives toward the hub: big corridors deep, small ones shallow
    depth = 0.55 + 0.35 * (v / max_val)
    qx, qy = (sx + tx) / 2 * (1 - depth), (sy + ty) / 2 * (1 - depth)
    pts = []
    for k in range(25):
        u = k / 24
        pts.append(
            ((1 - u) ** 2 * sx + 2 * u * (1 - u) * qx + u**2 * tx, (1 - u) ** 2 * sy + 2 * u * (1 - u) * qy + u**2 * ty)
        )
    ribbon_series.append((s, t, v, pts, r_inner * ext))  # ribbon width = arc length of its slot

# Style: one color per series (ribbons translucent by source, then the opaque arcs)
series_colors = [with_alpha(node_colors[s], 0.30 + 0.45 * v / max_val) for s, _, v, _, _ in ribbon_series]
series_colors += node_colors + node_colors
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=series_colors,
    value_colors=[None] * (len(ribbon_series) + n) + node_colors,
    font_family=FONT,
    title_font_family=FONT,
    value_font_family=FONT,
    title_font_size=66,
    value_font_size=LABEL_SIZE,
    value_label_font_size=LABEL_SIZE,
    value_label_font_family=FONT,
    stroke_width=2,
    opacity="1",
    opacity_hover="1",
)

# pygal's own .reactive rule sets every path's width, so each series' width goes in by series index
widths = [w for *_, w in ribbon_series] + [band] * n
opaque = " stroke-opacity: 1 !important;"
width_css = "".join(
    f".serie-{k} .line {{stroke-width: {w:.2f}px !important; stroke-linecap: butt; stroke-linejoin: round;{opaque if k >= len(ribbon_series) else ''}}}"
    for k, w in enumerate(widths)
)
label_css = ".text-overlay text.label {font-weight: bold; text-anchor: middle !important;}"
chart = make_chart(custom_style, plot_w / 2, plot_h / 2, width_css + label_css)

for s, t, v, pts, _ in ribbon_series:
    tip = f"{continents[s]} → {continents[t]}: {v:g}k/yr"
    chart.add(tip, pts, show_dots=True, dots_size=3, formatter=lambda _, tip=tip: tip)

labels = []
for i, name in enumerate(continents):
    a0 = arc_start[i]
    a1 = a0 - rad_per_unit * totals[i]
    arc_pts = [
        (r_mid * math.cos(a0 + (a1 - a0) * k / 40), r_mid * math.sin(a0 + (a1 - a0) * k / 40)) for k in range(41)
    ]
    mid = (a0 + a1) / 2
    half_text = 0.38 * LABEL_SIZE * len(str(name))
    lx = (r_outer + 60) * math.cos(mid) + math.cos(mid) * half_text
    ly = (r_outer + 60) * math.sin(mid) + math.sin(mid) * LABEL_SIZE * 1.2
    chart.add(
        name,
        arc_pts,
        show_dots=True,
        dots_size=3,
        formatter=lambda _, i=i: f"{continents[i]}: {totals[i]:g}k/yr total flow",
    )
    labels.append((name, lx, ly))

# One single-point series per label: pygal prints the label of its point
for name, lx, ly in labels:
    chart.add(f"{name} label", [{"value": (lx, ly), "label": name}], show_dots=True, dots_size=3)

# Save (PNG, SVG and interactive HTML with hover tooltips)
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
