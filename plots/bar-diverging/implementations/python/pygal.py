"""anyplot.ai
bar-diverging: Diverging Bar Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys

import numpy as np
import pandas as pd


if sys.path[0] == os.path.dirname(os.path.abspath(__file__)):
    sys.path.pop(0)

import pygal
from pygal.style import Style


# Theme tokens from prompts/default-style-guide.md
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions; brand green for positive, matte-red semantic anchor for negative
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
POSITIVE_COLOR = IMPRINT_PALETTE[0]
NEGATIVE_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Satisfaction score (-100 to +100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
# Positive = satisfied, negative = dissatisfied
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Customer Support",
            "Product Quality",
            "Shipping Speed",
            "Website Experience",
            "Return Process",
            "Price Value",
            "Mobile App",
            "Documentation",
            "Response Time",
            "Overall Experience",
        ],
        SCORE: [72, 45, -23, 58, -45, 31, -12, -38, 64, 52],
    }
)

# Plot: reads only df and the constants above
# Sort by value so the chart runs from the most negative to the largest positive bar
table = df.sort_values(SCORE, kind="stable")
bound = 50 * np.ceil(table[SCORE].abs().max() / 50)

# Custom style with theme-adaptive colors and proper font sizing.
# Title is longer than the 67-char baseline, so its size is scaled down
# proportionally (see prompts/plot-generator.md "Title fontsize must scale").
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(POSITIVE_COLOR, NEGATIVE_COLOR),
    opacity="1",
    opacity_hover="1",
    title_font_size=60,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=36,
    value_colors=("#1A1A17", "#F0EFE8"),
    tooltip_font_size=32,
    stroke_width=2.5,
)

# Horizontal stacked bars: each row holds one full-height bar, centered on its category (long labels read best horizontally)
chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="Customer Satisfaction Survey · bar-diverging · python · pygal · anyplot.ai",
    x_title=SCORE,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    show_x_guides=True,
    show_y_guides=False,
    print_values=True,
    print_values_position="center",
    value_formatter=lambda x: f"{x:+.0f}" if x else "0",
    range=(-bound, bound),
    margin=40,
    spacing=16,
    truncate_label=-1,
    css=["file://style.css", "file://graph.css", "inline:.rect { stroke-width: 0 !important; }"],
)


# Separate positive and negative series for legend clarity
# A row without a value in a series stacks as 0; its formatter prints nothing, so each row shows one label
def signed(v):
    return f"{v:+.0f}" if v else ""


chart.add("Satisfied", [v if v >= 0 else None for v in table[SCORE]], formatter=signed)
chart.add("Dissatisfied", [v if v < 0 else None for v in table[SCORE]], formatter=signed)
chart.x_labels = table[DEPARTMENT].tolist()

# Save outputs with theme-suffixed filenames
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
