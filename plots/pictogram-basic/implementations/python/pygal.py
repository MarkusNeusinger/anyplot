"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import math
import os
import re
import sys


# The script is named pygal.py — prevent it from shadowing the installed pygal package.
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _script_dir]

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ICON_UNIT = 5  # one icon stands for this many units of VALUE

# Columns: set these to your table's column names
CATEGORY = "Fruit"  # role: category
VALUE = "Production (thousand tonnes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("fruit.csv")
df = pd.DataFrame({CATEGORY: ["Apples", "Oranges", "Bananas", "Grapes", "Mangoes"], VALUE: [35, 22, 18, 15, 8]})

# Plot: one icon per ICON_UNIT, the remainder as a partly filled icon at the row's end
n_rows = len(df)
n_cols = math.ceil(df[VALUE].max() / ICON_UNIT)
icons_label = f"1 icon = {ICON_UNIT}k t"  # the legend swatch (series color, rounded below) is the icon the rows use
ICON_R = 100  # icon radius in px on the 3200 x 1800 canvas
STROKE = 9
RING_R = ICON_R - STROKE / 2  # centre line of the outline ring
ARC_STEPS = 48

points = []
partials = []  # (x, y, share) of each partly filled icon
for row, (name, value) in enumerate(zip(df[CATEGORY], df[VALUE], strict=True)):
    y = n_rows - row
    full, rest = divmod(value, ICON_UNIT)
    # every icon names its fruit and that fruit's total in the hover text
    tip = {"label": str(name), "formatter": lambda _, total=value: f"{total:g}k t"}
    points += [{"value": (col + 1, y), **tip} for col in range(int(full))]
    if rest:
        x = int(full) + 1
        partials.append((x, y, rest / ICON_UNIT))
        # the empty icon: outline only, transparent inside so the hover reaches it
        outline = f"fill:transparent;stroke:{IMPRINT_PALETTE[0]};stroke-width:{STROKE}"
        points.append({"value": (x, y), "node": {"r": RING_R, "style": outline}, **tip})

title = "Fruit Production · pictogram-basic · python · pygal · anyplot.ai"
title_fontsize = max(44, round(66 * (67 / len(title) if len(title) > 67 else 1.0)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=title_fontsize,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=52,
    value_font_size=36,
    tooltip_font_size=40,  # hover text: more than half the size of the category labels
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
    font_family="Helvetica, Arial, sans-serif",
)

# The fill of a partial icon is a circular segment in data units, so its size in px per data
# unit is read from the dots of a first render (same layout, placeholder fills), then drawn again.
fills = [[(0, 0), (0, 0)] for _ in partials]
for _ in range(2):
    chart = pygal.XY(
        width=3200,
        height=1800,
        style=custom_style,
        title=title,
        stroke=False,
        dots_size=ICON_R,
        show_legend=True,
        legend_at_bottom=True,
        legend_box_size=2 * 40,
        css=[
            "file://style.css",
            "file://graph.css",
            "inline:.legend rect { rx: 50%; ry: 50%; }",
            f"inline:.series .line {{ fill: {IMPRINT_PALETTE[0]}; stroke: {IMPRINT_PALETTE[0]}; pointer-events: none; }}",
        ],
        truncate_legend=-1,
        show_x_guides=False,
        show_y_guides=False,
        show_x_labels=False,
        show_minor_x_labels=False,
        margin=40,
        margin_left=60,
        margin_right=60,
        margin_top=60,
        margin_bottom=60,
        xrange=(0.5, n_cols + 0.5),
        range=(0.45, n_rows + 0.55),
        include_x_axis=False,
        print_values=False,
        value_formatter=lambda v: f"{v:g}",
        tooltip_border_radius=10,
    )
    chart._fill = lambda values: values  # a filled shape closes on itself, not down to the axis
    chart.y_labels = [{"value": n_rows - i, "label": str(name)} for i, name in enumerate(df[CATEGORY])]
    chart.add(icons_label, points)
    for shape in fills:  # no title: the legend lists the icon only
        chart.add(None, shape, fill=True, stroke=True, show_dots=False)
    svg = chart.render()

    # px per data unit of the drawn layout, from the centres of the icon dots
    dots = [(float(cx), float(cy)) for cx, cy in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', svg.decode())]
    xs = [p["value"][0] for p in points]
    ys = [p["value"][1] for p in points]
    px_x = (max(d[0] for d in dots) - min(d[0] for d in dots)) / ((max(xs) - min(xs)) or 1) or None
    px_y = (max(d[1] for d in dots) - min(d[1] for d in dots)) / ((max(ys) - min(ys)) or 1) or None
    px_x, px_y = px_x or px_y, px_y or px_x

    # left part of the icon, as wide as the fraction of the icon's width
    fills = []
    for x, y, share in partials:
        cut = min(max(-ICON_R + 2 * ICON_R * share, -RING_R), RING_R)
        start = math.acos(cut / RING_R)
        arc = [start + (2 * math.pi - 2 * start) * k / ARC_STEPS for k in range(ARC_STEPS + 1)]
        shape = [(x + RING_R * math.cos(a) / px_x, y + RING_R * math.sin(a) / px_y) for a in arc]
        fills.append(shape + shape[:1])


# Save: theme-suffixed filenames, PNG + interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
