""" anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — a single sample uses it alone

# Constants
ROW_TARGET = 12  # the leaf unit is the power of ten that keeps the stems to about this many rows

# Columns: set these to your table's column names
WAIT_TIME = "Waiting time (minutes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("waiting_times.csv")
np.random.seed(42)
df = pd.DataFrame({WAIT_TIME: np.round(np.random.gamma(shape=2.6, scale=8.5, size=42) + 2)})

# Plot: stems and leaves are derived from df
values = df[WAIT_TIME].dropna().to_numpy(dtype=float)
spread = np.ptp(values)
leaf_unit = 10.0 ** np.floor(np.log10(spread / ROW_TARGET)) if spread > ROW_TARGET else 1.0
units = np.sort(np.round(values / leaf_unit).astype(int))  # values rounded to the leaf unit first
stems, leaves = np.divmod(units, 10)
stem_range = np.arange(stems.min(), stems.max() + 1)  # empty stems keep their row
rows = [units[stems == stem] for stem in stem_range]
widest = max(len(row) for row in rows)
decimals = max(0, -int(np.floor(np.log10(leaf_unit))))
stem_scale = f"{10 * leaf_unit:g}"

middle = len(units) // 2
key = f"{stems[middle]} | {leaves[middle]} = {units[middle] * leaf_unit:.{decimals}f}"
title = "City Service Desk Waits · stem-leaf-basic · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BRAND,) * widest,  # every leaf position is the same single sample
    value_colors=(INK,) * widest,  # leaf digits stand on the page, not on tiles
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=72,
    major_label_font_size=72,
    legend_font_size=44,
    value_font_size=76,
    title_font_family="sans-serif",
    label_font_family="monospace",
    major_label_font_family="monospace",
    value_font_family="monospace",
    opacity="0",  # the stacked slots only place the digits; no bar is drawn
    opacity_hover="0.25",
)

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"{WAIT_TIME} · key: {key}",
    y_title=f"Stem ({stem_scale}s)",
    formatter=lambda _: "",  # a row shorter than the widest prints nothing in its empty slots
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    range=(0, max(widest, 1)),
    # the zero line of the leaf-count axis is the divider; its count labels stay hidden
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.axis.x text, .axis.x .guide.line {{display: none}} "
        f".axis.x .axis.line {{stroke: {INK} !important; stroke-width: 8 !important}} "
        ".series .rect {stroke: none !important}",
    ],
    print_values=True,
    print_values_position="center",
    margin_left=60,
    margin_right=80,
    margin_top=50,
    margin_bottom=50,
    spacing=40,
)
chart.x_labels = [str(stem) for stem in stem_range[::-1]]  # pygal stacks rows bottom up: smallest stem on top
for position in range(widest):
    chart.add(
        f"Leaf {position + 1}",
        [
            {
                "value": 1,
                "formatter": lambda _, digit=int(row[position] % 10): str(digit),
                "label": f"{row[position] * leaf_unit:.{decimals}f}",
            }
            if position < len(row)
            else None
            for row in rows[::-1]
        ],
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
