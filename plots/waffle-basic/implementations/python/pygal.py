"""anyplot.ai
waffle-basic: Basic Waffle Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os
import sys

import pandas as pd


_cwd = sys.path[0] if sys.path[0] else "."
if _cwd in sys.path:
    sys.path.remove(_cwd)

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _cwd)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GRID_COLS = 10  # squares per row; the grid is square, so each square is 1 % of the whole
GRID_ROWS = 10
GAP = 16  # gap between squares in px: a stroke in the page color around every square

# Columns
CATEGORY = "category"  # role: category
VALUE = "value"  # role: value

# Data
df = pd.DataFrame({CATEGORY: ["Operations", "Marketing", "R&D", "Admin"], VALUE: [42, 28, 18, 12]})

# Plot
# Whole squares per category, cumulative rounding so the blocks together fill the grid exactly
total_squares = GRID_COLS * GRID_ROWS
share = df[VALUE].cumsum() / df[VALUE].sum()
edges = (share * total_squares).round().astype(int).tolist()
square_category = []
for i, edge in enumerate(edges):
    square_category += [i] * (edge - len(square_category))

# One stacked-bar layer per run of one category inside one grid row, filled from the bottom row up
layers = []
for row in range(GRID_ROWS):
    row_squares = square_category[row * GRID_COLS : (row + 1) * GRID_COLS]
    for category_index in dict.fromkeys(row_squares):
        values = [1 if c == category_index else None for c in row_squares]
        layers.append((category_index, values + [None] * (GRID_COLS - len(values))))

first_seen = set()
legend_titles = []
for category_index, _ in layers:
    if category_index in first_seen:
        legend_titles.append(None)  # one legend entry per category, not per layer
    else:
        first_seen.add(category_index)
        name = df[CATEGORY].iloc[category_index]
        legend_titles.append(f"{name} ({df[VALUE].iloc[category_index] / df[VALUE].sum() * 100:.0f}%)")

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[category_index % len(IMPRINT_PALETTE)] for category_index, _ in layers),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=48,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="Budget Allocation · waffle-basic · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=False,
    legend_box_size=48,
    truncate_legend=40,
    margin=50,
    margin_left=330,
    margin_right=640,
    margin_bottom=150,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    range=(0, GRID_ROWS),
    rounded_bars=18,
    css=["file://style.css", "file://graph.css", f"inline:.bar .rect {{ stroke: {PAGE_BG}; stroke-width: {GAP}px; }}"],
)
for title, (_, values) in zip(legend_titles, layers, strict=True):
    chart.add(title, values)

chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
