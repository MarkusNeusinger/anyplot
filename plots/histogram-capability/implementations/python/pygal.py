"""anyplot.ai
histogram-capability: Process Capability Plot with Specification Limits
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import sys


# Script filename shadows the installed `pygal` package when run as `python pygal.py`;
# dropping the script directory from sys.path lets the real package resolve.
sys.path.pop(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402
from scipy import stats  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MEASUREMENT = "Shaft Diameter (mm)"  # role: measurement
LSL = "LSL"  # role: lsl
USL = "USL"  # role: usl
TARGET = "Target"  # role: target

# Data: replace this block with your own table, for example df = pd.read_csv("shafts.csv")
np.random.seed(42)
df = pd.DataFrame({MEASUREMENT: np.random.normal(loc=10.002, scale=0.012, size=200)})
df[LSL] = 9.95
df[USL] = 10.05
df[TARGET] = 10.00

# Plot: reads only df and the constants above
values = df[MEASUREMENT].dropna().to_numpy()
lsl, usl, target = df[LSL].iloc[0], df[USL].iloc[0], df[TARGET].iloc[0]
mean = values.mean()
sigma = values.std(ddof=1)
cp = (usl - lsl) / (6 * sigma)
cpk = min((usl - mean) / (3 * sigma), (mean - lsl) / (3 * sigma))

counts, bin_edges = np.histogram(values, bins=20)
bin_width = bin_edges[1] - bin_edges[0]
x_curve = np.linspace(mean - 4 * sigma, mean + 4 * sigma, 120)
y_curve = stats.norm.pdf(x_curve, mean, sigma) * len(values) * bin_width
dx_curve = x_curve[1] - x_curve[0]
y_ceil = float(counts.max() * 1.25)
line_hw = (usl - lsl) * 0.0012  # half width of a reference line, as a share of the tolerance band

title = f"histogram-capability · python · pygal · anyplot.ai  |  Cp = {cp:.2f}  ·  Cpk = {cpk:.2f}"
title_font_size = max(44, round(66 * 67 / len(title))) if len(title) > 67 else 66

# Semantic exception: red for the specification limits, theme ink for the mean
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], IMPRINT_PALETTE[4], IMPRINT_PALETTE[4], IMPRINT_PALETTE[3], INK),
    title_font_size=title_font_size,
    label_font_size=52,
    major_label_font_size=52,
    legend_font_size=52,
    value_font_size=36,
    stroke_width=2.5,
    font_family="'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
)

chart = pygal.Histogram(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=MEASUREMENT,
    y_title="Frequency",
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=28,
    show_y_guides=True,
    show_x_guides=False,
    truncate_label=-1,
    truncate_legend=-1,
    margin_top=60,
    margin_right=120,
    margin_bottom=60,
    margin_left=30,
    x_value_formatter=lambda x: f"{x:.3f}",
    y_value_formatter=lambda y: f"{y:.0f}",
    xrange=(lsl - 0.004, usl + 0.004),
    range=(0, y_ceil),
    css=[
        "file://style.css",
        f"inline:.plot .background {{ fill: {PAGE_BG} !important; stroke: none !important; }}",
        f"inline:.graph > .background {{ fill: {PAGE_BG} !important; stroke: none !important; }}",
        "inline:.axis .guides .line { stroke-width: 0.8px; opacity: 0.25; }",
        "inline:.axis.x > path.line { stroke: none !important; }",
        "inline:.axis.y > path.line { stroke: none !important; }",
        "inline:text.title { font-weight: 600 !important; }",
        "inline:text.plot_title { text-anchor: middle; }",
        f"inline:.legends text {{ fill: {INK} !important; }}",
        "inline:.serie-1 { opacity: 0.55 !important; }",
        "inline:.serie-1 { opacity: 0.6 !important; }",
        "inline:.serie-2 { opacity: 0.5 !important; }",
        "inline:.axis.x text { text-anchor: middle; }",
        "inline:.serie-3 { opacity: 1 !important; }",
        "inline:.serie-4 { opacity: 1 !important; }",
        "inline:.serie-5 { opacity: 1 !important; }",
    ],
    js=[],
)

chart.add(
    "Measurements",
    [(float(c), float(a), float(b)) for c, a, b in zip(counts, bin_edges[:-1], bin_edges[1:], strict=True)],
)
chart.add("Normal fit", [(float(y), float(x), float(x + dx_curve)) for x, y in zip(x_curve, y_curve, strict=True)])
chart.add(f"LSL ({lsl:.2f})", [(y_ceil, float(lsl - line_hw), float(lsl + line_hw))])
chart.add(f"USL ({usl:.2f})", [(y_ceil, float(usl - line_hw), float(usl + line_hw))])
chart.add(f"Target ({target:.2f})", [(y_ceil, float(target - line_hw), float(target + line_hw))])
chart.add(f"Mean ({mean:.3f})", [(y_ceil * 0.9, float(mean - line_hw), float(mean + line_hw))])

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
