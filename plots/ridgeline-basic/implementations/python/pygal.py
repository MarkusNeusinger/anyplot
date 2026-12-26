"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import math
import os
import sys
from itertools import pairwise

import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde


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
RIDGE_SPACING = 1.0  # vertical distance between neighboring baselines
RIDGE_HEIGHT = 2.4 * RIDGE_SPACING  # the tallest ridge rises 2.4 baseline spacings
X_FLOOR = 0  # film lengths cannot run below zero minutes
X_STEP = 25  # one faint vertical line per tick, at every label

# Columns: set these to your table's column names
DECADE = "Decade"  # role: group
LENGTH = "Film length (min)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("films.csv")
rng = np.random.default_rng(42)
decades = ["1930s", "1940s", "1950s", "1960s", "1970s", "1980s", "1990s", "2000s", "2010s"]
film_counts = [95, 110, 130, 150, 170, 190, 220, 250, 290]
short_share = [0.35, 0.25, 0, 0, 0, 0, 0, 0, 0]  # short films near 25 min before the 1950s
feature_median = [78, 80, 90, 94, 97, 100, 103, 106, 110]  # the single feature hump moves up
feature_sigma = [0.20, 0.20, 0.19, 0.30, 0.22, 0.18, 0.17, 0.17, 0.18]  # widest in the 1960s
lengths = []
for count, share, median, sigma in zip(film_counts, short_share, feature_median, feature_sigma, strict=True):
    is_short = rng.random(count) < share
    short = 25 * np.exp(0.22 * rng.normal(size=count))
    feature = median * np.exp(sigma * rng.normal(size=count))
    lengths.append(np.where(is_short, short, feature))
df = pd.DataFrame({DECADE: np.repeat(decades, film_counts), LENGTH: np.concatenate(lengths)})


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


groups = list(dict.fromkeys(df[DECADE]))
n_groups = len(groups)
samples = [df.loc[df[DECADE] == g, LENGTH].dropna().to_numpy() for g in groups]
x_hi = math.ceil(df[LENGTH].max() / X_STEP) * X_STEP

# Gaussian KDE per group (Silverman bandwidth), drawn from its smallest to its largest value only,
# on one shared density scale
curves = []
for values in samples:
    x_curve = np.linspace(values.min(), values.max(), 150)
    curves.append((x_curve, gaussian_kde(values, bw_method="silverman")(x_curve)))
peak = max(density.max() for _, density in curves)

# One ramp step per decade, first decade at the low end
colors = tuple(ramp_color(SEQ_MARKS, i / max(n_groups - 1, 1)) for i in range(n_groups))

title = "Film Length by Decade · ridgeline-basic · python · pygal · anyplot.ai"
title_font_size = max(44, round(66 * min(1.0, 67 / len(title))))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=colors,
    title_font_size=title_font_size,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=48,
    # Opaque fills: each lower ridge hides what lies behind it
    opacity=1,
    opacity_hover=1,
    stroke_opacity=1,
    stroke_width=4,
    dot_opacity=0,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=LENGTH,
    y_title="",
    show_legend=False,
    stroke=True,
    fill=True,
    dots_size=5,
    show_x_guides=True,
    show_y_guides=False,
    range=(
        -0.3 * RIDGE_SPACING,
        max((n_groups - 1 - i) * RIDGE_SPACING + d.max() / peak * RIDGE_HEIGHT for i, (_, d) in enumerate(curves))
        * 1.03,
    ),
    xrange=(X_FLOOR, x_hi),
    margin_bottom=40,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        # equal faint vertical lines at every label; each ridge edged in the page color
        f"inline:.axis.x .guides .line {{ stroke: {INK_MUTED}; stroke-opacity: 0.3; stroke-width: 2px; }}",
        f"inline:.series .line {{ stroke: {PAGE_BG}; }}",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
    ],
)
chart.x_labels = list(range(X_FLOOR, x_hi + 1, X_STEP))

# Group labels sit at each ridge's baseline, first decade on top
chart.y_labels = [{"value": (n_groups - 1 - i) * RIDGE_SPACING, "label": str(group)} for i, group in enumerate(groups)]

# Ridges from the top one (back) to the bottom one (front): each lower ridge lies in front
for i, (group, (x_curve, density)) in enumerate(zip(groups, curves, strict=True)):
    baseline = (n_groups - 1 - i) * RIDGE_SPACING
    ridge = (density / peak * RIDGE_HEIGHT)[::-1]
    top_edge = [(float(x), float(baseline + d)) for x, d in zip(x_curve[::-1], ridge, strict=True)]
    bottom_edge = [(float(x), float(baseline)) for x in x_curve]
    chart.add(
        str(group), bottom_edge + top_edge + [bottom_edge[0]], formatter=lambda p, g=group: f"{g}: {p[0]:.0f} min"
    )

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
