""" anyplot.ai
slope-basic: Basic Slope Chart (Slopegraph)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import os
import sys


# Pop script dir so this file (pygal.py) doesn't shadow the installed pygal package
_script_dir = sys.path.pop(0)
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _script_dir)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for an increase, position 5 as the semantic anchor for a decrease
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_INCREASE = IMPRINT_PALETTE[0]
COLOR_DECREASE = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
PRODUCT = "Product category"  # role: entity
Q1 = "Q1 2024"  # role: value_start
Q4 = "Q4 2024"  # role: value_end
UNIT = "Sales (thousands of units)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        PRODUCT: [
            "Electronics",
            "Apparel",
            "Furniture",
            "Automotive",
            "Food & Bev",
            "Sporting Goods",
            "Home Decor",
            "Office Supplies",
            "Beauty",
            "Toys",
        ],
        Q1: [75, 82, 103, 26, 68, 40, 89, 61, 96, 54],
        Q4: [90, 58, 114, 74, 66, 82, 98, 42, 106, 50],
    }
)

# Plot: increasing lines first, then decreasing, so colors follow the actual direction
rising = df[df[Q4] >= df[Q1]]
falling = df[df[Q4] < df[Q1]]
ordered = pd.concat([rising, falling])
series_colors = tuple([COLOR_INCREASE] * len(rising) + [COLOR_DECREASE] * len(falling))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    value_colors=tuple([INK] * len(series_colors)),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    value_label_font_size=44,
    # value_font_size drives pygal's dot-to-label offset (x/y = dot + value_font_size),
    # not just the (unused, print_values=False) value text itself — raised well past
    # the default 16 so category labels clear the y-axis line at the Q1 column.
    value_font_size=32,
    stroke_width=6,
)

# Slope chart: Line chart with only 2 x-axis time points.
# The legend is omitted — each line carries its category name at both endpoints
# (print_labels); the direction colors are explained in the x-axis title.
vmin = float(min(df[Q1].min(), df[Q4].min()))
vmax = float(max(df[Q1].max(), df[Q4].max()))
chart = pygal.XY(
    width=3200,
    height=1800,
    title="slope-basic · python · pygal · anyplot.ai",
    x_title="Time Period (green = increase, red = decrease)",
    y_title=UNIT,
    style=custom_style,
    show_dots=True,
    dots_size=18,
    show_y_guides=True,
    show_x_guides=False,
    show_legend=False,
    interpolate=None,
    margin=140,
    print_values=False,
    print_labels=True,
    range=(vmin - 10, vmax + 6),
    xrange=(-0.36, 1.36),
    x_value_formatter=lambda x: {0: Q1, 1: Q4}.get(round(x), ""),
    css=[
        "file://style.css",
        "file://graph.css",
        # Start labels: right-aligned, left of the start dots, centred on them
        "inline:.text-overlay text.label:first-child { text-anchor: end; transform: translate(-64px, -28px); }",
    ],
)

chart.x_labels = [0, 1]
chart.x_labels_major = [0, 1]

for name, start, end in zip(ordered[PRODUCT], ordered[Q1], ordered[Q4], strict=True):
    chart.add(name, [{"value": (0, float(start)), "label": name}, {"value": (1, float(end)), "label": name}])

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
