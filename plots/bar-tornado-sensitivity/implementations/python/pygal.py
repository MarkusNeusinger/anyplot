"""anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import importlib.util
import math
import os
import sys

import pandas as pd


# Prevent this file (pygal.py) from shadowing the installed pygal package
pygal_spec = importlib.util.find_spec("pygal")
if pygal_spec and pygal_spec.origin != __file__:
    import pygal
    from pygal.style import Style
else:
    _here = os.path.dirname(os.path.abspath(__file__))
    sys.path = [p for p in sys.path if os.path.abspath(p) != _here]
    try:
        import pygal
        from pygal.style import Style
    finally:
        sys.path.insert(0, _here)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — canonical order; first series always #009E73
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
PARAMETER = "Parameter"  # role: parameter
LOW_VALUE = "NPV at low input ($M)"  # role: low_value
HIGH_VALUE = "NPV at high input ($M)"  # role: high_value
BASE_VALUE = "Base case NPV ($M)"  # role: base_value

# Data: NPV sensitivity analysis for a capital investment project (base case NPV = $2.5M);
# replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
df = pd.DataFrame(
    {
        PARAMETER: [
            "Discount Rate",
            "Revenue Growth",
            "Material Cost",
            "Labor Cost",
            "Tax Rate",
            "Salvage Value",
            "Initial Investment",
            "Operating Margin",
            "Inflation Rate",
        ],
        LOW_VALUE: [3.8, 1.6, 2.9, 2.7, 2.9, 2.3, 2.8, 1.9, 2.3],
        HIGH_VALUE: [1.4, 3.6, 2.0, 2.2, 2.1, 2.7, 2.2, 3.2, 2.6],
        BASE_VALUE: [2.5] * 9,
    }
)

# Plot: reads only df and the constants above
base_value = df[BASE_VALUE].iloc[0]
table = df.assign(
    low_dev=df[LOW_VALUE] - df[BASE_VALUE],
    high_dev=df[HIGH_VALUE] - df[BASE_VALUE],
    total_range=(df[HIGH_VALUE] - df[LOW_VALUE]).abs(),
)
# Ascending sort: pygal draws the last-added x_label at the top
table = table.sort_values("total_range", kind="stable").reset_index(drop=True)

# Mark the top driver (last in ascending sort = widest bar = top of chart)
labels = table[PARAMETER].tolist()
labels[-1] = f"* {labels[-1]}"

# Symmetric value axis, rounded up to 0.1 above the largest deviation
axis_limit = math.ceil(max(table["low_dev"].abs().max(), table["high_dev"].abs().max()) * 1.05 * 10) / 10

# Title with length-based fontsize scaling (67-char baseline at size 66)
title_text = "NPV Sensitivity Analysis · bar-tornado-sensitivity · python · pygal · anyplot.ai"
n = len(title_text)
title_fs = max(round(66 * 67 / n), 44) if n > 67 else 66  # floor 44

# Style — Imprint palette, theme-adaptive chrome
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    value_colors=("#1A1A17", "#1A1A17"),
    title_font_size=title_fs,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=36,
    tooltip_font_size=36,
    title_font_family="Helvetica, Arial, sans-serif",
    label_font_family="Helvetica, Arial, sans-serif",
    value_font_family="Helvetica, Arial, sans-serif",
    legend_font_family="Helvetica, Arial, sans-serif",
    major_label_font_family="Helvetica, Arial, sans-serif",
)

# Plot — HorizontalStackedBar with zero reference line (tornado shape)
chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title_text,
    x_title=f"Change in NPV ($M) from base case ${base_value:.1f}M  |  * = top driver",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=30,
    show_x_guides=False,
    show_y_guides=False,
    y_labels_major=[0],
    range=(-axis_limit, axis_limit),
    print_values=True,
    print_values_position="center",
    value_formatter=lambda x: f"{x:+.1f}" if x else "",
    margin=50,
    margin_left=80,
    margin_right=50,
    margin_bottom=110,
    spacing=24,
    truncate_label=-1,
    rounded_bars=8,
    zero=0,
)

chart.x_labels = labels

# Dict-based values provide rich interactive tooltips — distinctive pygal feature
low_series = [
    {"value": v, "label": f"{p}: NPV ${base_value + v:.1f}M (base ${base_value}M)"}
    for v, p in zip(table["low_dev"], labels, strict=True)
]
high_series = [
    {"value": v, "label": f"{p}: NPV ${base_value + v:.1f}M (base ${base_value}M)"}
    for v, p in zip(table["high_dev"], labels, strict=True)
]

chart.add("Low Input Effect", low_series)
chart.add("High Input Effect", high_series)

# Save — interactive HTML + static PNG (pygal is an interactive library)
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
chart.render_to_png(f"plot-{THEME}.png")
