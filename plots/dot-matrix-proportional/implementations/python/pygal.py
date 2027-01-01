"""anyplot.ai
dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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
TOTAL = "Employees surveyed"  # role: total

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {CATEGORY: ["Prefer Remote", "Prefer Office", "Hybrid Model"], COUNT: [42, 31, 27], TOTAL: [100, 100, 100]}
)

# Plot: one dot per unit, filled left to right and top to bottom
total = int(df[TOTAL].max())
cols = math.ceil(math.sqrt(total))
rows = math.ceil(total / cols)

TITLE = "Work Preferences · dot-matrix-proportional · python · pygal · anyplot.ai"
title_size = min(66, int(0.9 * 2400 / (0.6 * len(TITLE))))  # monospace glyphs are ~0.6 em wide

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=44,
    stroke_width=2.5,
)

chart = pygal.XY(
    style=custom_style,
    width=2400,
    height=2400,
    title=TITLE,
    stroke=False,
    dots_size=46,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    legend_at_bottom=True,
    legend_box_size=44,
    x_title=f"Each dot = 1 of {total} employees\n ",  # trailing blank line keeps the caption clear of the legend
    xrange=(-0.6, cols - 0.4),
    range=(-0.6, rows - 0.4),
    margin_left=150,
    margin_right=150,
    margin_bottom=70,
    tooltip_fancy_mode=False,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.tooltip { pointer-events: none; }",  # the box never blocks the dots under it
        f"inline:.tooltip text {{ fill: {INK}; }}",
        "inline:.tooltip .value { font-size: 1em; }",  # as large as the legend text
    ],
)

start = 0
for name, count in zip(df[CATEGORY], df[COUNT].fillna(0), strict=True):
    points = [(float(i % cols), float(rows - 1 - i // cols)) for i in range(start, start + int(count))]
    share = 100 * count / total
    share_text = f"{share:.1f}" if 0 < share < 1 else f"{share:.0f}"
    hover = f"{name}: {int(count)} of {total} ({share_text}%)"
    chart.add(f"{name} ({count})", points, formatter=lambda _, text=hover: text)
    start += int(count)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
