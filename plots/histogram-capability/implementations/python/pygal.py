"""anyplot.ai
histogram-capability: Process Capability Plot with Specification Limits
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MEASUREMENT = "Shaft Diameter (mm)"  # role: measurement
LSL = "LSL (mm)"  # role: lsl
USL = "USL (mm)"  # role: usl
TARGET = "Target (mm)"  # role: target

# Data: replace this block with your own table, for example df = pd.read_csv("shafts.csv")
np.random.seed(42)
df = pd.DataFrame(
    {MEASUREMENT: np.random.normal(loc=10.002, scale=0.012, size=200), LSL: 9.95, USL: 10.05, TARGET: 10.00}
)

# Plot: reads only df and the constants above
values = df[MEASUREMENT].to_numpy()
lsl, usl, target = df[LSL].iloc[0], df[USL].iloc[0], df[TARGET].iloc[0]
mean = np.nanmean(values)
sigma = np.nanstd(values, ddof=1)
cp = (usl - lsl) / (6 * sigma)
cpk = min((usl - mean) / (3 * sigma), (mean - lsl) / (3 * sigma))

# Histogram as one stepped outline, closed at zero so the bars stay contiguous
counts, edges = np.histogram(values[~np.isnan(values)], bins=20)
steps = [(edges[0], 0.0)]
for count, left, right in zip(counts, edges[:-1], edges[1:], strict=True):
    steps += [(left, count), (right, count)]
steps.append((edges[-1], 0.0))

# Normal fit scaled to the bar heights (count per bin = n * pdf * bin width)
x_curve = np.linspace(mean - 4 * sigma, mean + 4 * sigma, 160)
y_curve = stats.norm.pdf(x_curve, mean, sigma) * len(values) * (edges[1] - edges[0])

y_top = float(max(counts.max(), y_curve.max()) * 1.18)
span = usl - lsl
ticks = [float(t) for t in np.linspace(lsl, usl, 5)]

# Title: the mandated format; Cp and Cpk are named in the legend entry of the fit
title = "histogram-capability · python · pygal · anyplot.ai"
title_font_size = 66
capability_text = f"Cp = {cp:.2f}  ·  Cpk = {cpk:.2f}"

# Style: green histogram, lavender fit, red limits, blue target, ink mean
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], IMPRINT_PALETTE[4], IMPRINT_PALETTE[4], IMPRINT_PALETTE[2], INK),
    opacity="0.45",
    opacity_hover="0.6",
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    font_family="'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=MEASUREMENT,
    y_title="Frequency",
    legend_at_bottom=True,
    legend_box_size=22,
    show_x_guides=False,
    show_y_guides=True,
    show_dots=False,
    truncate_label=-1,
    truncate_legend=-1,
    margin_top=60,
    margin_right=120,
    margin_bottom=60,
    margin_left=30,
    x_labels=ticks,
    x_value_formatter=lambda x: f"{x:.3f}",
    y_value_formatter=lambda y: f"{y:.0f}",
    xrange=(lsl - 0.12 * span, usl + 0.12 * span),
    range=(0, y_top),
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.serie-1 .line, .serie-2 .line, .serie-3 .line, .serie-4 .line, .serie-5 .line { stroke-width: 8px !important; stroke-opacity: 1 !important; }",
        "inline:.axis .guides .line { stroke-width: 0.8px; opacity: 0.25; }",
        "inline:.axis.x > path.line { stroke: none; }",
        "inline:.axis.y > path.line { stroke: none; }",
        "inline:text.title { font-weight: 600; }",
        f"inline:.legends text {{ fill: {INK}; }}",
    ],
)

chart.add("Measurements", [(float(x), float(y)) for x, y in steps], fill=True, stroke_style={"width": 4})
chart.add(
    f"Normal fit ({capability_text})",
    [(float(x), float(y)) for x, y in zip(x_curve, y_curve, strict=True)],
    stroke_style={"width": 9},
)
chart.add(f"LSL ({lsl:.2f})", [(float(lsl), 0.0), (float(lsl), y_top)], stroke_style={"width": 9, "dasharray": "30,16"})
chart.add(f"USL ({usl:.2f})", [(float(usl), 0.0), (float(usl), y_top)], stroke_style={"width": 9, "dasharray": "30,16"})
chart.add(
    f"Target ({target:.2f})",
    [(float(target), 0.0), (float(target), y_top)],
    stroke_style={"width": 7, "dasharray": "4,14", "linecap": "round"},
)
chart.add(
    f"Mean ({mean:.3f})", [(float(mean), 0.0), (float(mean), y_top)], stroke_style={"width": 5, "dasharray": "14,10"}
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
