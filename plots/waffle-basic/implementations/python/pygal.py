""" anyplot.ai
waffle-basic: Basic Waffle Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-31
"""

import os
import re

import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
ROWS = 10
COLS = 10
BAR_MARGIN = 0.06  # pygal's share of a column left empty on each side of a bar
GAP = 2 * BAR_MARGIN / (1 - 2 * BAR_MARGIN)  # row gap in squares, equal to the column gap
LEGEND_BOX = 48
LEGEND_FONT = 44

POINT_VALUE = "value"  # pygal's key for the number of a styled point
CATEGORY = "category"  # role: category
VALUE = "value"  # role: value

# Data
df = pd.DataFrame({CATEGORY: ["Operations", "Marketing", "R&D", "Admin"], VALUE: [42, 28, 18, 12]})

# Plot
# Cumulative rounding: each category gets whole squares and together they fill the grid
shares = df[VALUE].fillna(0) / df[VALUE].sum()
edges = (shares.cumsum() * ROWS * COLS).round().astype(int).tolist()
square_category = [sum(i >= edge for edge in edges) for i in range(ROWS * COLS)]
labels = [f"{name} ({share:.0%})" for name, share in zip(df[CATEGORY], shares, strict=True)]

# One StackedBar layer per run of a category in a grid row; the y axis is inverted, so the top row goes in first
layers = []
for row in range(ROWS):
    if row > 0:
        layers.append((None, [{POINT_VALUE: GAP, "color": "transparent"}] * COLS, True))
    cells = square_category[row * COLS : (row + 1) * COLS]
    for k, label in enumerate(labels):
        if k in cells:
            values = [
                {POINT_VALUE: 1, "color": IMPRINT[k % len(IMPRINT)], "label": label, "formatter": lambda _: ""}
                if c == k
                else None
                for c in cells
            ]
            layers.append((label, values, False))

layer_colors = ["transparent" if is_gap else IMPRINT[labels.index(title) % len(IMPRINT)] for title, _, is_gap in layers]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(layer_colors),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=LEGEND_FONT,
    value_font_size=36,
    stroke_width=2.5,
)

# pygal reserves a legend line for every layer; margin_bottom takes back the unused ones
legend_columns = 2
legend_rows = -(-len(labels) // legend_columns)
legend_line = max(LEGEND_BOX, LEGEND_FONT)
reserved = 10 + legend_line * round(len(layers) // legend_columns - 1) * 1.5 + legend_line
needed = 10 + legend_line * (legend_rows - 1) * 1.5 + legend_line

# The gaps between rows carry no tooltip
gap_selectors = ", ".join(f".serie-{i}" for i, layer in enumerate(layers) if layer[2])
gap_rule = f"inline:{gap_selectors} {{pointer-events: none}}"

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="Budget Allocation · waffle-basic · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=legend_columns,
    legend_box_size=LEGEND_BOX,
    margin=50,
    margin_bottom=50 + needed - reserved + 25,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    range=(0, ROWS + (ROWS - 1) * GAP),
    rounded_bars=10,
    inverse_y_axis=True,
    css=["file://style.css", "file://graph.css", gap_rule],
)
seen = set()
for title, values, _ in layers:
    first = title if title not in seen else None
    seen.add(title)
    chart.add(first, values)

# The plot area is as high as pygal leaves it; its width is set so every square is as tall as it is wide
plot_height = float(re.search(r'class="plot"><rect[^>]*height="([\d.]+)"', chart.render().decode()).group(1))
grid_width = plot_height / (ROWS + (ROWS - 1) * GAP) * (1 - 2 * BAR_MARGIN) ** -1 * COLS
side_margin = (3200 - grid_width) / 2
chart.margin_left = chart.margin_right = side_margin

chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
