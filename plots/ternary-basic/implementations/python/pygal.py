"""anyplot.ai
ternary-basic: Basic Ternary Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import math
import os
import re

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 is the single series' color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
H = math.sqrt(3) / 2  # height of the unit equilateral triangle
GRID_LEVELS = [0.2, 0.4, 0.6, 0.8]  # grid and tick steps, share of the total

# Columns: set these to your table's column names
COPPER = "Copper (%)"  # role: component_a
TIN = "Tin (%)"  # role: component_b
ZINC = "Zinc (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("alloys.csv")
df = pd.DataFrame(
    {
        COPPER: [88, 94, 78, 90, 85, 70, 60, 65, 55, 50, 33, 30, 24, 40, 20, 28, 75, 45, 13, 12],
        TIN: [12, 6, 22, 5, 5, 0, 5, 25, 35, 10, 34, 35, 38, 40, 65, 22, 12, 17, 52, 15],
        ZINC: [0, 0, 0, 5, 10, 30, 35, 10, 10, 40, 33, 35, 38, 20, 15, 50, 13, 38, 35, 73],
    }
)

# Plot: reads only df and the constants above
total = df[[COPPER, TIN, ZINC]].sum(axis=1)
points = list(zip(0.5 * (2 * df[TIN] + df[COPPER]) / total, H * df[COPPER] / total, strict=True))

vertex_copper = (0.5, H)
vertex_tin = (1.0, 0.0)
vertex_zinc = (0.0, 0.0)

# Grid lines: each set runs parallel to the side opposite its component's vertex.
# Each entry is its own segment; pygal's XY chart has no gap marker inside one series.
grid_segments = []
for p in GRID_LEVELS:
    grid_segments.append([(0.5 * p, H * p), (1 - 0.5 * p, H * p)])  # copper = p
    grid_segments.append([(p, 0.0), (0.5 * (1 + p), H * (1 - p))])  # tin = p
    grid_segments.append([(1 - p, 0.0), (0.5 * (1 - p), H * (1 - p))])  # zinc = p

# Edge scales, one component per edge in cyclic order. Each tick continues its grid line
# past the edge: copper on the left edge, tin on the right edge, zinc on the base.
tick_len = 0.035
tick_segments = []
tick_labels = []  # (text, tip of the tick, text-anchor, extra pixels down)
for p in GRID_LEVELS:
    label = f"{round(p * 100)}"
    x0, y0 = 0.5 * p, H * p
    tick_segments.append([(x0, y0), (x0 - tick_len, y0)])
    tick_labels.append((label, (x0 - tick_len - 0.012, y0), "end", 15))

    x0, y0 = 0.5 * (1 + p), H * (1 - p)
    tip = (x0 + 0.5 * tick_len, y0 + H * tick_len)
    tick_segments.append([(x0, y0), tip])
    tick_labels.append((label, (tip[0] + 0.012, tip[1]), "start", 15))

    x0 = 1 - p
    tip = (x0 + 0.5 * tick_len, -H * tick_len)
    tick_segments.append([(x0, 0.0), tip])
    tick_labels.append((label, (tip[0], tip[1] - 0.02), "middle", 30))

title = "Copper-Tin-Zinc Alloys · ternary-basic · python · pygal · anyplot.ai"
title_font_size = 50

# One chart.add() call per series (boundary, grid segments, the points, tick segments);
# Style.colors is indexed by that same series order.
series_colors = [INK] + [INK_MUTED] * len(grid_segments) + [BRAND] + [INK] * len(tick_segments)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(series_colors),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=0.85,
)

x_range = (-0.1, 1.1)
y_range = (-0.13, H + 0.1)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    title=title,
    stroke=False,
    include_x_axis=False,
    xrange=x_range,
    range=y_range,
    explicit_size=True,
    margin_top=60,
    margin_right=40,
    margin_bottom=40,
    margin_left=40,
)

chart.add(
    None, [vertex_zinc, vertex_tin, vertex_copper, vertex_zinc], stroke=True, show_dots=False, stroke_style={"width": 4}
)
for segment in grid_segments:
    chart.add(None, segment, stroke=True, show_dots=False, stroke_style={"width": 1.5, "dasharray": "8,5"})


def shares_text(point):
    """Tooltip text: the three shares of a point, recovered from its triangle position."""
    copper = point[1] / H
    tin = point[0] - 0.5 * copper
    return f"{COPPER}: {round(copper * 100)} · {TIN}: {round(tin * 100)} · {ZINC}: {round((1 - copper - tin) * 100)}"


chart.add("Alloys", points, stroke=False, dots_size=24, formatter=shares_text)
for segment in tick_segments:
    chart.add(None, segment, stroke=True, show_dots=False, stroke_style={"width": 2.5})


def boundary_pixels(svg):
    """Pixel corners (zinc, tin, copper) of the boundary triangle pygal drew, and the overlay offset."""
    dx, dy = (
        float(v) for v in re.search(r'translate\(([\d.\-]+), ?([\d.\-]+)\)"\s*class="plot overlay"', svg).groups()
    )
    segment = svg[svg.index('<g class="series serie-0') : svg.index('<g class="series serie-1')]
    path_d = re.search(r'<path d="([^"]+)"', segment).group(1)
    corners = [tuple(float(v) for v in m) for m in re.findall(r"(-?\d+\.\d+) (-?\d+\.\d+)", path_d)[:3]]
    return corners, dx, dy


# pygal scales x and y independently. Measure the pixels per unit of a first render,
# then widen the x range so that one unit is as long on x as on y: equal triangle sides.
svg_content = chart.render().decode("utf-8")
(zinc_px, tin_px, copper_px), _, _ = boundary_pixels(svg_content)
plot_width = (tin_px[0] - zinc_px[0]) * (x_range[1] - x_range[0])
x_span = plot_width / ((zinc_px[1] - copper_px[1]) / H)
chart.xrange = (0.5 - x_span / 2, 0.5 + x_span / 2)

svg_content = chart.render().decode("utf-8")
(zinc_px, tin_px, copper_px), overlay_dx, overlay_dy = boundary_pixels(svg_content)
origin_x, origin_y = zinc_px[0] + overlay_dx, zinc_px[1] + overlay_dy
scale_x = tin_px[0] - zinc_px[0]
scale_y = (zinc_px[1] - copper_px[1]) / H


def to_px(x, y):
    return origin_x + scale_x * x, origin_y - scale_y * y


vertex_labels = [
    (COPPER.upper(), (0.5, H + 0.05), "middle", 0),
    (TIN.upper(), (1.0, -0.075), "middle", 15),
    (ZINC.upper(), (0.0, -0.075), "middle", 15),
]

labels_svg = ""
for name, (x, y), anchor, dy in vertex_labels:
    px, py = to_px(x, y)
    labels_svg += (
        f'  <text x="{px:.1f}" y="{py + dy:.1f}" text-anchor="{anchor}" font-size="56" '
        f'font-weight="bold" fill="{INK}" font-family="sans-serif">{name}</text>\n'
    )
for text, (x, y), anchor, dy in tick_labels:
    px, py = to_px(x, y)
    labels_svg += (
        f'  <text x="{px:.1f}" y="{py + dy:.1f}" text-anchor="{anchor}" font-size="42" '
        f'fill="{INK_MUTED}" font-family="sans-serif">{text}</text>\n'
    )

svg_content = svg_content.replace("</svg>", labels_svg + "</svg>")

with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg_content)

cairosvg.svg2png(bytestring=svg_content.encode("utf-8"), write_to=f"plot-{THEME}.png")
