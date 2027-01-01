""" anyplot.ai
pp-basic: Probability-Probability (P-P) Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os
import sys


# This file is named pygal.py, which shadows the installed `pygal` package when
# run as `python pygal.py`; dropping the script directory from sys.path lets the
# real package resolve.
sys.path.pop(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402
from scipy.stats import norm  # noqa: E402


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order; position 1 is the brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
OBSERVED = "Tensile strength (MPa)"  # role: observed
DISTRIBUTION = "Theoretical distribution"  # role: theoretical_distribution

# Data: replace this block with your own table, for example df = pd.read_csv("rods.csv")
# Quality-control scenario: 200 tensile-strength measurements from steel rods, a
# compliant production run mixed with a heat-treatment drift batch (skewed).
np.random.seed(42)
compliant = np.random.normal(520, 35, 160)
anomalous = np.random.exponential(30, 40) + 480
df = pd.DataFrame({OBSERVED: np.concatenate([compliant, anomalous]), DISTRIBUTION: "normal"})

# Plot: reads only df and the constants above
observed = np.sort(df[OBSERVED].to_numpy())
n = len(observed)
distribution = df[DISTRIBUTION].iloc[0]

# Fit the normal parameters from the sample
mu = observed.mean()
sigma = observed.std(ddof=1)

# Empirical CDF with plotting position i/(n+1); theoretical CDF Phi((x - mu) / sigma)
empirical_cdf = np.arange(1, n + 1) / (n + 1)
theoretical_cdf = norm.cdf(observed, mu, sigma)
points = [
    {"value": (float(t), float(e)), "label": f"#{i} · {x:.0f} MPa"}
    for i, (x, t, e) in enumerate(zip(observed, theoretical_cdf, empirical_cdf, strict=True), start=1)
]

# Style: one pygal Style carries every theme token. Font sizes are unitless
# source pixels (default-style-guide.md "Why the Native-pixel numbers look bigger").
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    opacity=".75",
    opacity_hover="1",
    colors=(INK, IMPRINT_PALETTE[0]),  # reference line first, then the data
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    value_font_size=36,
    tooltip_font_size=34,
    stroke_width=6,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    font_family="Helvetica Neue, Helvetica, Arial, sans-serif",
)

# Square canvas (2400x2400) keeps the 45-degree diagonal at 45 degrees
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="pp-basic · python · pygal · anyplot.ai",
    x_title=f"Theoretical CDF ({distribution}, fitted)",
    y_title=f"Empirical CDF ({OBSERVED.split(' (')[0].lower()})",
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=28,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    xrange=(0, 1),
    range=(0, 1),
    x_labels=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
    y_labels=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
    print_values=False,
    tooltip_fancy_mode=True,
    explicit_size=True,
    margin_bottom=40,
    margin_top=30,
    margin_left=30,
    margin_right=40,
    truncate_legend=-1,
)

# 45-degree reference line (perfect fit), added first so the points sit on top
chart.add(
    "Perfect fit (y = x)",
    [(0, 0), (1, 1)],
    stroke=True,
    show_dots=False,
    stroke_dasharray="16, 10",
    stroke_style={"linecap": "round"},
    formatter=lambda x, y: "Reference: y = x",
)
chart.add(
    f"Observations (n = {n})",
    points,
    dots_size=10,
    formatter=lambda xy: f"Theoretical {xy[0]:.3f} · Empirical {xy[1]:.3f}",
)

# Save: theme-suffixed PNG (gallery) + interactive HTML (pygal is interactive)
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
