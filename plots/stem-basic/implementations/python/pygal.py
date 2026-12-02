""" anyplot.ai
stem-basic: Basic Stem Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os
import sys

import numpy as np
import pandas as pd


# Pop script dir so this file (pygal.py) doesn't shadow the installed pygal package
_script_dir = sys.path.pop(0)
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _script_dir)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: brand green is the single series
BRAND = "#009E73"

# Columns: set these to your table's column names
SAMPLE = "Sample Index (n)"  # role: x
AMPLITUDE = "Amplitude (a.u.)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
np.random.seed(42)
n_points = 30
sample_index = np.arange(n_points)
df = pd.DataFrame(
    {
        SAMPLE: sample_index,
        AMPLITUDE: np.exp(-sample_index / 8) * np.sin(sample_index * 0.8) * 2 + np.random.randn(n_points) * 0.1,
    }
)

# Plot
n_stems = len(df)
title = "stem-basic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BRAND,) * n_stems,
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title=title,
    x_title=SAMPLE,
    y_title=AMPLITUDE,
    style=custom_style,
    show_dots=True,
    dots_size=10,
    stroke=True,
    stroke_style={"width": 5},
    show_x_guides=False,
    show_y_guides=True,
    show_legend=False,
    value_formatter=lambda v: f"{v:.1f}",
    x_value_formatter=lambda v: f"{v:.0f}",
    margin=80,
)

# Each stem is its own series: baseline anchor (dot suppressed) -> peak marker,
# so no connector line is drawn between stems and every marker has one size.
for x, y in zip(df[SAMPLE], df[AMPLITUDE], strict=True):
    chart.add(
        f"n={x}",
        [{"value": (float(x), 0.0), "node": {"r": 0}}, {"value": (float(x), float(y)), "label": f"n={x}, a={y:.3f}"}],
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
