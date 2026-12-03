"""anyplot.ai
box-horizontal: Horizontal Box Plot
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-12
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
BOX_PX = 130  # box thickness in pixels
WHISKER_PX = 7

# Column names
JOB_TITLE = "Job title"  # role: categories
SALARY = "Salary (USD)"  # role: values

# Data: salaries by job title, 100 employees each
np.random.seed(42)
titles = ["Software Engineer", "Data Scientist", "Product Manager", "Designer", "DevOps Engineer"]
means = [125000, 130000, 140000, 105000, 135000]
spreads = [20000, 22000, 25000, 18000, 21000]
df = pd.DataFrame(
    {
        JOB_TITLE: np.repeat(titles, 100),
        SALARY: np.concatenate([np.random.normal(m, s, 100) for m, s in zip(means, spreads, strict=True)]),
    }
)

# Plot: box statistics per category, sorted by median (lowest at the bottom)
groups = {title: g[SALARY].dropna().to_numpy() for title, g in df.groupby(JOB_TITLE, sort=False)}
order = sorted(groups, key=lambda t: np.median(groups[t]))
span = np.nanmax(df[SALARY]) - np.nanmin(df[SALARY])
lo_axis = np.floor((np.nanmin(df[SALARY]) - 0.04 * span) / 10000) * 10000
hi_axis = np.ceil((np.nanmax(df[SALARY]) + 0.04 * span) / 10000) * 10000
tick = 20000
median_half = 0.0025 * (hi_axis - lo_axis)

boxes, whiskers, medians, outliers = [], [], [], []
for row, title in enumerate(order):
    vals = groups[title]
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    iqr = q3 - q1
    inside = vals[(vals >= q1 - 1.5 * iqr) & (vals <= q3 + 1.5 * iqr)]
    whiskers.append([(inside.min(), row), (inside.max(), row)])
    boxes.append([(q1, row), (q3, row)])
    medians.append([(med - median_half, row), (med + median_half, row)])
    outliers += [(v, row) for v in vals if v < inside.min() or v > inside.max()]

series_colors = (
    [INK_MUTED] * len(order) + [IMPRINT_PALETTE[0]] * len(order) + [INK] * len(order) + [INK_MUTED]
)  # whiskers, boxes, medians, outliers

# pygal's own rule for a series' path wins over stroke_style, so the widths are repeated with !important
stroke_css = "".join(
    f".series.serie-{i} .line{{stroke-width:{px}px !important;stroke-opacity:1 !important}}"
    for i, px in enumerate([WHISKER_PX] * len(order) + [BOX_PX] * len(order) * 2)
)

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(series_colors),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    title="box-horizontal · python · pygal · anyplot.ai",
    x_title=SALARY,
    show_legend=False,
    show_x_guides=True,
    show_y_guides=False,
    xrange=(lo_axis, hi_axis),
    range=(-0.6, len(order) - 0.4),
    x_labels=list(np.arange(lo_axis, hi_axis + 1, tick)),
    x_value_formatter=lambda v: f"{v:,.0f}",
    y_labels=[{"value": i, "label": t} for i, t in enumerate(order)],
    margin=40,
    margin_right=110,
    margin_left=60,
    dots_size=0,
    css=["file://style.css", "file://graph.css", f"inline:{stroke_css}"],
)

# Whisker lines, then boxes (thick strokes), then median ticks, then outliers
for row in range(len(order)):
    chart.add(None, whiskers[row], stroke_style={"width": WHISKER_PX, "linecap": "butt"}, show_dots=False)
for row in range(len(order)):
    chart.add(None, boxes[row], stroke_style={"width": BOX_PX, "linecap": "butt"}, show_dots=False)
for row in range(len(order)):
    chart.add(None, medians[row], stroke_style={"width": BOX_PX, "linecap": "butt"}, show_dots=False)
chart.add(None, outliers, stroke=False, dots_size=14)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
