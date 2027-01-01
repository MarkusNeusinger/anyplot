"""anyplot.ai
qq-basic: Basic Q-Q Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import sys


sys.path.pop(0)  # prevent this file from shadowing the installed pygal package

import os
from statistics import NormalDist

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, first series is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SAMPLE = "Sample Quantiles (ms)"  # role: sample

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv")
# API response times (ms): a fast, tightly-clustered core plus an occasional
# slow request, producing the right-skewed tail that QQ plots surface.
np.random.seed(42)
baseline = np.random.normal(150, 18, 80)
slow_tail = 150 + np.random.exponential(35, 20)
df = pd.DataFrame({SAMPLE: np.concatenate([baseline, slow_tail])})

# Plot: reads only df and the constants above
sample = np.sort(df[SAMPLE].dropna().to_numpy())
n = len(sample)

# Theoretical quantiles of the standard normal at the plotting positions
nd = NormalDist()
probabilities = (np.arange(1, n + 1) - 0.5) / n
theoretical_quantiles = np.array([nd.inv_cdf(float(p)) for p in probabilities])

# Theoretical quantiles are unitless z-scores while the sample is in ms, so the
# fitted reference line uses the sample's own mean/std (y = mean + std * x),
# the standard QQ convention (scipy.stats.probplot, statsmodels qqplot).
theo_margin = (theoretical_quantiles.max() - theoretical_quantiles.min()) * 0.1
line_x_min = theoretical_quantiles.min() - theo_margin
line_x_max = theoretical_quantiles.max() + theo_margin
sample_mean = sample.mean()
sample_std = sample.std()

points = list(zip(theoretical_quantiles.tolist(), sample.tolist(), strict=True))
reference_line = [
    (line_x_min, sample_mean + sample_std * line_x_min),
    (line_x_max, sample_mean + sample_std * line_x_max),
]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    # series 1 = brand green points, series 2 (reference line) = theme ink
    colors=(IMPRINT_PALETTE[0], INK),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="qq-basic · python · pygal · anyplot.ai",
    x_title="Theoretical Quantiles",
    y_title=SAMPLE,
    show_legend=True,
    legend_at_bottom=True,
    dots_size=13,
    stroke=False,
    show_x_guides=False,
    show_y_guides=True,
)

chart.add("Sample", points, formatter=lambda p: f"{p[1]:.0f} ms at z = {p[0]:.2f}")
chart.add("Reference (Normal Fit)", reference_line, stroke=True, show_dots=False, dots_size=0)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
