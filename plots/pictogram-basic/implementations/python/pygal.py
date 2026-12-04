"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import math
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
MAX_ICONS = 8  # the longest row holds at most this many icons
GAP = 0.25  # space between two icons, in icon widths

# Columns
CATEGORY = "Fruit"  # role: category
TONNES = "Production (thousand tonnes)"  # role: value

# Data — fruit production, descending so row length compares like bar length
df = pd.DataFrame({CATEGORY: ["Apples", "Oranges", "Bananas", "Grapes", "Mangoes"], TONNES: [35, 22, 18, 15, 8]})

# Plot: each icon is one stacked bar segment of width 1; a partial icon is a segment cut to its fraction
raw_unit = df[TONNES].max() / MAX_ICONS
magnitude = 10 ** math.floor(math.log10(raw_unit))
icon_unit = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_unit)  # 5 for the sample
counts = (df[TONNES].fillna(0) / icon_unit).tolist()[::-1]  # bottom row first, so the largest ends on top
max_icons = int(max(counts)) + 1
legend_title = f"1 icon = {icon_unit:g}k tonnes"

title = "Fruit Production · pictogram-basic · python · pygal · anyplot.ai"
title_fontsize = max(44, round(66 * (67 / len(title) if len(title) > 67 else 1.0)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(c for _ in range(max_icons) for c in (IMPRINT_PALETTE[0], "transparent")),
    opacity="1",
    opacity_hover="1",
    title_font_size=title_fontsize,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=52,
    value_font_size=36,
    stroke_width=0,
    font_family="Helvetica, Arial, sans-serif",
)

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=64,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=True,
    margin=50,
    margin_top=80,
    margin_bottom=20,
    margin_left=60,
    margin_right=80,
    range=(0, max_icons * (1 + GAP)),
    truncate_label=-1,
    truncate_legend=-1,
    print_values=False,
)
chart.x_labels = df[CATEGORY].tolist()[::-1]
for k in range(max_icons):
    left = [c - k for c in counts]
    chart.add(legend_title if k == 0 else None, [min(v, 1.0) if v > 1e-9 else None for v in left])
    chart.add(None, [GAP if v > 1 + 1e-9 else None for v in left])

# Save — theme-suffixed filenames, PNG + interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
