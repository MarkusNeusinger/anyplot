""" anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-02
"""

import os
import re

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
START_COLOR = IMPRINT_PALETTE[0]  # brand green, always the first series
END_COLOR = IMPRINT_PALETTE[1]  # lavender
CONNECTOR = INK_SOFT  # theme-adaptive neutral connector line

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
SURFACE = "Surface"  # role: start_value
DEPTH_20M = "20 m depth"  # role: end_value

# Data: replace this block with your own table, for example df = pd.read_csv("lake.csv")
# An invented lake: monthly mean water temperature (°C) at the surface and at 20 m depth
df = pd.DataFrame(
    {
        MONTH: [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ],
        SURFACE: [2.1, 0.6, 1.9, 6.0, 12.0, 17.5, 20.2, 20.9, 16.8, 11.2, 5.6, 3.0],
        DEPTH_20M: [3.6, 2.8, 3.0, 3.9, 4.8, 5.9, 6.6, 7.5, 8.3, 8.1, 5.7, 4.6],
    }
)

# Plot
# Months keep their calendar order: the first row is on top
rows = df.dropna(subset=[SURFACE, DEPTH_20M])
names = rows[MONTH].astype(str).tolist()
starts = rows[SURFACE].tolist()
ends = rows[DEPTH_20M].tolist()
n = len(names)
ys = list(range(n, 0, -1))

# Category labels carry the depth-minus-surface difference, e.g. "July (−13.6)"
y_labels = [
    {"label": f"{name} ({end - start:+.1f})".replace("-", "−"), "value": y}
    for name, start, end, y in zip(names, starts, ends, ys, strict=True)
]

# Title: scale the font size for the long mandated title
title = "Lake Temperature by Month · dumbbell-basic · python · pygal · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
title_font_size = max(44, round(66 * ratio))

# Value axis: a little room around the dots, whatever the table holds
lo, hi = min(starts + ends), max(starts + ends)
pad = max((hi - lo) * 0.05, 1.0)

# Faint guides: the page color mixed with the ink
GUIDE = "#C4C2B8" if THEME == "light" else "#45443F"

# Colors: one neutral for all connectors, then the two dot colors
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=GUIDE,
    major_guide_stroke_color=GUIDE,
    colors=(CONNECTOR, START_COLOR, END_COLOR),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=56,
    stroke_width=2.5,
    opacity=1.0,
    opacity_hover=0.85,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title="Mean water temperature (°C)",
    y_title=f"{MONTH} (depth minus surface, °C)",
    show_legend=True,
    legend_at_bottom=False,
    legend_box_size=44,
    margin=80,
    margin_top=150,
    show_x_guides=True,
    show_y_guides=False,
    xrange=(lo - pad, hi + pad),
    range=(0.5, n + 0.5),
    y_labels=y_labels,
    truncate_legend=-1,
    truncate_label=-1,
    stroke=False,
    allow_interruptions=True,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        # round legend keys, like the dots; the legend is not clickable
        "inline:.legends .legend rect { rx: 22px; ry: 22px; }",
        "inline:.legends .legend { pointer-events: none; }",
        "inline:.legends { transform: translate(1060px, 150px); }",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
    ],
)

# Connector lines first so they sit underneath the dots: one series, interrupted between rows
connectors = []
for start, end, y in zip(starts, ends, ys, strict=True):
    connectors += [(start, y), (end, y), None]
chart.add(None, connectors[:-1], stroke=True, show_dots=False, stroke_style={"width": 5, "linecap": "round"})

# Surface dots, then 20 m depth dots; hovering reads e.g. "Surface" / "July: 20.2 °C"
for series, values in ((SURFACE, starts), (DEPTH_20M, ends)):
    points = [{"value": (v, y), "label": f"{name}: {v:.1f} °C"} for name, v, y in zip(names, values, ys, strict=True)]
    chart.add(series, points, stroke=False, dots_size=24, formatter=lambda _point: "")

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
# The page shows the tooltip of the dots only: the axes' own tooltips (a bare tick number) are dropped
page = re.sub(
    r"(<g class=\"guides\">(?:(?!</g>).)*?)<title>[^<]*</title>", r"\1", chart.render().decode("utf-8"), flags=re.S
)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(page)
