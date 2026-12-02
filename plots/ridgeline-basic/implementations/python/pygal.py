"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import math
import os
import sys
from itertools import pairwise

import numpy as np
import pandas as pd


# Pop script directory so local pygal.py doesn't shadow the installed package
_script_dir = sys.path.pop(0)
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _script_dir)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored shapes on the page), (position, hex) stops low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
RIDGE_HEIGHT = 3.0  # height of the tallest ridge, in baseline-spacing units of 1.2
RIDGE_SPACING = 1.2  # vertical distance between neighboring baselines (~60 % overlap)

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (°C)"  # role: value
MONTH = "Month"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temps = [2, 4, 8, 13, 18, 22, 25, 24, 19, 13, 7, 3]
df = pd.DataFrame(
    {
        MONTH: np.repeat(months, 100),
        TEMPERATURE: np.concatenate([np.random.normal(base, 3, 100) for base in base_temps]),
    }
)


# Plot: reads only df and the constants above
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


groups = list(dict.fromkeys(df[MONTH]))
samples = [df.loc[df[MONTH] == g, TEMPERATURE].dropna().to_numpy() for g in groups]
x_lo, x_hi = float(df[TEMPERATURE].min()) - 5, float(df[TEMPERATURE].max()) + 5
x_range = np.linspace(x_lo, x_hi, 150)

# Gaussian KDE per group (Silverman bandwidth), one shared density scale
densities = []
for values in samples:
    n = len(values)
    bandwidth = n ** (-1 / 5) * np.std(values)
    kernel = np.exp(-0.5 * ((x_range[:, None] - values[None, :]) / bandwidth) ** 2)
    densities.append(kernel.sum(axis=1) / (n * bandwidth * np.sqrt(2 * np.pi)))
peak = max(d.max() for d in densities)

# Ridge color follows the group's mean temperature along the Imprint ramp
means = np.array([values.mean() for values in samples])
spread = means.max() - means.min()
colors = tuple(ramp_color(SEQ_MARKS, (m - means.min()) / spread if spread > 0 else 0.0) for m in means)

title = "Monthly Temperature Distributions · ridgeline-basic · python · pygal · anyplot.ai"
title_font_size = max(44, round(66 * min(1.0, 67 / len(title))))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=colors[::-1],  # series are added last group first
    title_font_size=title_font_size,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    # Opaque fills drawn back-to-front: a neighbor simply occludes what lies behind it
    opacity=1,
    opacity_hover=1,
    stroke_opacity=0,
)

n_groups = len(groups)
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=TEMPERATURE,
    y_title="",
    show_legend=False,
    stroke=True,
    fill=True,
    dots_size=0,
    show_x_guides=False,
    show_y_guides=False,
    range=(-0.5, n_groups * RIDGE_SPACING + RIDGE_HEIGHT * 1.15),
    xrange=(x_lo, x_hi),
    margin_bottom=40,
)

# Group labels sit at each ridge's baseline, first group on top
chart.y_labels = [{"value": i * RIDGE_SPACING, "label": str(g)} for i, g in enumerate(reversed(groups))]

# Ridges back (last group) to front (first group); group names show in the HTML tooltips
for i, (group, density) in enumerate(zip(reversed(groups), reversed(densities), strict=True)):
    baseline = i * RIDGE_SPACING
    bottom_edge = [(float(x), float(baseline)) for x in x_range]
    top_edge = [
        (float(x), float(baseline + d))
        for x, d in zip(x_range[::-1], (density / peak * RIDGE_HEIGHT)[::-1], strict=True)
    ]
    chart.add(str(group), bottom_edge + top_edge + [bottom_edge[0]])

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
