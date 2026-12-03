"""anyplot.ai
pie-basic: Basic Pie Chart
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-28
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per slice in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CATEGORY = "Department"  # role: category
VALUE = "Share of budget (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Engineering", "Marketing", "Sales", "Operations", "Support", "Administration"],
        VALUE: [29.5, 22.2, 18.6, 14.1, 7.8, 7.8],
    }
)

# Plot: reads only df and the constants above
title = "Budget Allocation · pie-basic · python · pygal · anyplot.ai"
n = len(title)
title_font_size = max(44, round(66 * 67 / n)) if n > 67 else 66

# Label ink per slice: dark on light fills, white on dark fills, chosen by luminance
palette = IMPRINT_PALETTE[: len(df)]


def label_ink(hex_color):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return "#1A1A17" if 0.299 * r + 0.587 * g + 0.114 * b > 120 else "#FFFFFF"


custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=palette,
    opacity="1",
    opacity_hover="0.9",
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_colors=[label_ink(c) for c in palette],
    stroke_width=2.5,
)

chart = pygal.Pie(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    inner_radius=0,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=36,
    print_values=True,
    print_labels=False,
    print_values_position="center",
    value_formatter=lambda x: f"{x:.1f}%",
    margin=80,
    margin_bottom=120,
    truncate_legend=-1,
)

largest = df[VALUE].idxmax()
for i, (name, value) in enumerate(zip(df[CATEGORY], df[VALUE], strict=True)):
    # Page-colored stroke leaves a clean gap between slices in both themes
    slice_data = {"value": value, "style": f"stroke: {PAGE_BG}; stroke-width: 4"}
    # Pull the largest slice out of the circle for emphasis
    if i == largest:
        slice_data["node"] = {"transform": "translate(0, -80)"}
    chart.add(str(name), [slice_data])

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
