""" anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BEFORE_COLOR = IMPRINT_PALETTE[0]  # brand green, always the first series
AFTER_COLOR = IMPRINT_PALETTE[1]  # lavender
LOSS_COLOR = IMPRINT_PALETTE[4]  # Imprint matte red, semantic anchor for a drop
CONNECTOR = INK_SOFT  # theme-adaptive neutral connector line

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BEFORE = "Before policy change"  # role: start_value
AFTER = "After policy change"  # role: end_value

# Data: replace this block with your own table, for example df = pd.read_csv("satisfaction.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Engineering",
            "Sales",
            "Marketing",
            "Customer Support",
            "Finance",
            "Human Resources",
            "Operations",
            "Product",
            "Legal",
        ],
        BEFORE: [62, 71, 58, 45, 68, 52, 64, 73, 70],
        AFTER: [78, 82, 75, 69, 74, 71, 79, 85, 67],
    }
)

# Plot
# Sort by improvement: the largest gain at the top, a regression at the bottom
rows = df.dropna(subset=[BEFORE, AFTER])
rows = rows.assign(delta=rows[AFTER] - rows[BEFORE]).sort_values("delta", ascending=False, kind="stable")
names = rows[DEPARTMENT].astype(str).tolist()
starts = rows[BEFORE].tolist()
ends = rows[AFTER].tolist()
deltas = rows["delta"].tolist()
n = len(names)

# Top row = biggest improvement: y = n at the top, y = 1 at the bottom
ys = list(range(n, 0, -1))

# Category labels carry the delta for an at-a-glance reading, e.g. "Customer Support  (+24)"
y_labels = [{"label": f"{name}  ({delta:+g})", "value": y} for name, delta, y in zip(names, deltas, ys, strict=True)]

# Title: scale the font size for the long mandated title
title = "Employee Satisfaction · dumbbell-basic · python · pygal · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
title_font_size = max(44, round(66 * ratio))

# Colors: one per connector (red for a drop), then the two dot colors
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(LOSS_COLOR if d < 0 else CONNECTOR for d in deltas) + (BEFORE_COLOR, AFTER_COLOR),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=1.0,
    opacity_hover=0.85,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title="Satisfaction Score (out of 100)",
    y_title=DEPARTMENT,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=44,
    margin=80,
    margin_bottom=20,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(min(starts + ends) - 10, max(starts + ends) + 10),
    range=(0.5, n + 0.5),
    y_labels=y_labels,
    truncate_legend=-1,
    truncate_label=-1,
    stroke=False,
)

# Connector lines first so they sit underneath the dots
for start, end, y in zip(starts, ends, ys, strict=True):
    chart.add(None, [(start, y), (end, y)], stroke=True, show_dots=False, stroke_style={"width": 5, "linecap": "round"})

# Before dots, then after dots
for series, values in ((BEFORE, starts), (AFTER, ends)):
    points = [{"value": (v, y), "label": f"{name}: {v:g}"} for name, v, y in zip(names, values, ys, strict=True)]
    chart.add(series, points, stroke=False, dots_size=24)

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
