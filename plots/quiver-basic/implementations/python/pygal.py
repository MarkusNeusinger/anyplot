""" anyplot.ai
quiver-basic: Basic Quiver Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: 80/100 | Updated: 2026-12-02
"""

import importlib
import os
import sys
from itertools import chain

import numpy as np
import pandas as pd


# Remove script dir so 'pygal' resolves to the installed package, not this file
_d = os.path.abspath(os.path.dirname(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _d]
os.chdir(_d)

pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
WIND_LABELS = ["Calm / Light", "Moderate", "Fresh / Strong"]  # one magnitude bin each, weakest first
ARROW_LONGEST = 1.08  # longest arrow, in grid spacings, so it clears its neighbours
ARROW_SHORTEST = 0.345  # floor in grid spacings so near-zero vectors stay visible
HEAD_RATIO = 0.40
HEAD_ANGLE = 0.55

# Columns: set these to your table's column names
LONGITUDE = "Longitude (degrees)"  # role: x
LATITUDE = "Latitude (degrees)"  # role: y
WIND_U = "Eastward wind (u)"  # role: u
WIND_V = "Northward wind (v)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Counterclockwise wind rotation around a low-pressure centre (u=-y, v=x) on a 10x10 grid
grid_axis = np.linspace(-3, 3, 10)
gx, gy = np.meshgrid(grid_axis, grid_axis)
df = pd.DataFrame({LONGITUDE: gx.flatten(), LATITUDE: gy.flatten()})
df[WIND_U] = -df[LATITUDE]
df[WIND_V] = df[LONGITUDE]

# Plot: reads only df and the constants above
x_flat = df[LONGITUDE].to_numpy()
y_flat = df[LATITUDE].to_numpy()
U = df[WIND_U].to_numpy()
V = df[WIND_V].to_numpy()
magnitude = np.hypot(U, V)
norm_mag = magnitude / np.nanmax(magnitude)

spacing = np.diff(np.sort(df[LONGITUDE].unique())).min()
arrow_scale = ARROW_LONGEST * spacing / np.nanmax(magnitude)
min_arrow_len = ARROW_SHORTEST * spacing

num_bins = len(WIND_LABELS)

# Build each arrow as an isolated 9-item segment group, collected per bin
arrow_bins = [[] for _ in range(num_bins)]
for i in range(len(x_flat)):
    if not (magnitude[i] >= 0.01 and np.isfinite(x_flat[i] + y_flat[i])):  # skips missing values (NaN)
        continue
    x1, y1 = x_flat[i], y_flat[i]
    arrow_len = max(magnitude[i] * arrow_scale, min_arrow_len)
    angle = np.arctan2(V[i], U[i])
    x2 = x1 + arrow_len * np.cos(angle)
    y2 = y1 + arrow_len * np.sin(angle)
    head_size = arrow_len * HEAD_RATIO
    xl = x2 - head_size * np.cos(angle - HEAD_ANGLE)
    yl = y2 - head_size * np.sin(angle - HEAD_ANGLE)
    xr = x2 - head_size * np.cos(angle + HEAD_ANGLE)
    yr = y2 - head_size * np.sin(angle + HEAD_ANGLE)
    bin_idx = min(int(norm_mag[i] * num_bins), num_bins - 1)
    # Each arrow = shaft + two barb segments, each terminated with None
    arrow_bins[bin_idx].append([(x1, y1), (x2, y2), None, (x2, y2), (xl, yl), None, (x2, y2), (xr, yr), None])

# Shuffle arrow order within each bin to break the spatial row-order band patterns
# that make consecutive arrows appear visually connected even with None breaks
rng = np.random.RandomState(42)
arrow_series = []
for arrows in arrow_bins:
    arrows = arrows[:]
    rng.shuffle(arrows)
    arrow_series.append(list(chain.from_iterable(arrows)))

axis_limit = max(np.nanmax(np.abs(x_flat)), np.nanmax(np.abs(y_flat))) + 0.6

# Style
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

# Thin strokes + dot markers at each segment endpoint distinguish discrete arrows
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    stroke=True,
    stroke_style={"width": 7},
    show_dots=True,
    dot_size=3,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=num_bins,
    title="quiver-basic · python · pygal · anyplot.ai",
    x_title=LONGITUDE,
    y_title=LATITUDE,
    show_x_guides=True,
    show_y_guides=True,
    range=(-axis_limit, axis_limit),
    xrange=(-axis_limit, axis_limit),
)

for label, series in zip(WIND_LABELS, arrow_series, strict=True):
    if series:
        chart.add(label, series, allow_interruptions=True)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
