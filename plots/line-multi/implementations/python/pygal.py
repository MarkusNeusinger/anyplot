"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
LINES = ["Electronics", "Clothing", "Home Goods", "Sports"]  # role: y
SALES_LABEL = "Sales (thousands USD)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        LINES[0]: [45, 52, 48, 61, 55, 67, 72, 78, 69, 85, 92, 110],
        LINES[1]: [38, 42, 51, 48, 55, 62, 58, 65, 71, 68, 75, 88],
        LINES[2]: [28, 31, 35, 38, 42, 45, 48, 52, 49, 55, 62, 72],
        LINES[3]: [22, 25, 32, 45, 58, 65, 72, 68, 55, 42, 35, 28],
    }
)

# Plot: reads only df and the constants above

# Custom style with theme-adaptive colors
# Sizing per prompts/library/pygal.md "Sizing + Theme for 3200x1800 px"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    font_family='"Helvetica Neue", Helvetica, Arial, "DejaVu Sans", sans-serif',
    title_font_size=66,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    legend_box_size=30,
)

# Create chart
chart = pygal.Line(
    width=3200,
    height=1800,
    title="line-multi · python · pygal · anyplot.ai",
    x_title=MONTH,
    y_title=SALES_LABEL,
    style=custom_style,
    # Hermite/cardinal interpolation passes through every monthly value
    # exactly (unlike smoothing) while replacing the plain polyline with a
    # gently curved one — a distinctive pygal-only touch that lifts the
    # aesthetic beyond straight-segment defaults.
    interpolate="hermite",
    interpolation_parameters={"type": "cardinal", "c": 0.25},
    interpolation_precision=250,
    show_dots=True,
    dots_size=7,
    show_legend=True,
    legend_at_bottom=False,
    x_label_rotation=0,
    show_y_guides=True,
    show_x_guides=False,
    margin_top=140,
    margin_bottom=90,
    margin_left=100,
    margin_right=40,
    spacing=24,
)

# Add data series: the first line leads with a bolder solid stroke and larger
# dots; the others use distinct dash patterns for redundant encoding with color.
DASHES = ["10, 6", "3, 9", "14, 6, 2, 6"]
chart.x_labels = df[MONTH].tolist()
for i, line in enumerate(LINES):
    if i == 0:
        chart.add(str(line), df[line].tolist(), stroke_style={"width": 6}, dots_size=9)
    else:
        chart.add(str(line), df[line].tolist(), stroke_style={"width": 4.5, "dasharray": DASHES[(i - 1) % len(DASHES)]})

# Save as PNG and HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
