"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import sys


# The script is named pygal.py — prevent it from shadowing the installed pygal package.
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _script_dir]

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
ICON_UNIT = 5  # each dot represents 5 thousand tonnes

# Columns: set these to your table's column names
FRUIT = "Fruit"  # role: category
PRODUCTION = "Production (thousand tonnes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("fruit.csv")
df = pd.DataFrame({FRUIT: ["Apples", "Oranges", "Bananas", "Grapes", "Mangoes"], PRODUCTION: [35, 22, 18, 15, 8]})

# Plot: pygal takes plain lists, built from df
# Dot matrix: 1.0 = full icon, fraction = proportional partial, None = empty
categories = df[FRUIT].tolist()
values = df[PRODUCTION].tolist()
max_icons = max(int(-(-v // ICON_UNIT)) for v in values)
dot_data = {}
for cat, val in zip(categories, values, strict=True):
    full = int(val // ICON_UNIT)
    remainder = val % ICON_UNIT
    row = [1.0] * full
    if remainder:
        row.append(remainder / ICON_UNIT)  # proportional fraction for accurate partial
    row += [None] * (max_icons - len(row))
    dot_data[cat] = row

# Title length-aware font size (baseline: 67 chars → size 66)
title = "Fruit Production · pictogram-basic · python · pygal · anyplot.ai"
title_n = len(title)
title_fontsize = max(44, round(66 * (67 / title_n if title_n > 67 else 1.0)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=title_fontsize,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    font_family="Helvetica, Arial, sans-serif",
)

chart = pygal.Dot(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"Thousands of tonnes  ·  each dot = {ICON_UNIT}k t",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=5,
    legend_box_size=28,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=True,
    spacing=35,
    margin=50,
    margin_left=110,
    margin_right=80,
    margin_top=80,
    margin_bottom=170,
    x_label_rotation=0,
    truncate_label=-1,
    truncate_legend=-1,
    dot_size=46,
    print_values=False,
    stroke=False,
    value_formatter=lambda v: f"{int(round(v * ICON_UNIT))}k t" if v else "",
)

# X-axis labels show cumulative scale in thousands
chart.x_labels = [f"{(i + 1) * ICON_UNIT}k" for i in range(max_icons)]

# Add each category as a series — Imprint palette cycles in canonical order
for cat in categories:
    chart.add(cat, dot_data[cat])

# Save — theme-suffixed filenames, PNG + interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
