"""anyplot.ai
dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Created: 2026-05-08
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CATEGORY = "Work preference"  # role: category
COUNT = "Employees"  # role: count
TOTAL = "Survey size"  # role: total

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {CATEGORY: ["Prefer Remote", "Prefer Office", "Hybrid Model"], COUNT: [42, 31, 27], TOTAL: [100, 100, 100]}
)

# Plot: one dot per unit of the total, filled left to right and top to bottom
total = int(df[TOTAL].iloc[0])
cols = math.ceil(math.sqrt(total))
rows = math.ceil(total / cols)
positions = [(float(i % cols), float(rows - 1 - i // cols)) for i in range(total)]

runs = list(zip(df[CATEGORY], df[COUNT].astype(int), strict=True))
remainder = total - sum(count for _, count in runs)
if remainder > 0:  # dots that belong to no listed category stay in the grid as a neutral run
    runs.append(("Other", remainder))
colors = IMPRINT_PALETTE[: len(df)] + [INK_MUTED]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(colors),
    title_font_size=44,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    value_font_size=36,
    stroke_width=3,
)

title = "Employee Work Preferences · dot-matrix-proportional · python · pygal · anyplot.ai"

chart = pygal.XY(
    style=custom_style,
    width=2400,
    height=2400,
    title=title,
    stroke=False,
    dots_size=300 / cols,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=1,
    legend_box_size=44,
    x_title=f"{total} {COUNT.lower()} surveyed — each dot represents 1 person",
    margin=60,
    range=(-0.8, rows - 0.2),
    xrange=(-0.8, cols - 0.2),
)

start = 0
for name, count in runs:
    chart.add(f"{name} ({count})", positions[start : start + count])
    start += count

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
