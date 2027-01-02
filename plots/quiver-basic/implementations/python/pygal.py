"""anyplot.ai
quiver-basic: Basic Quiver Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import importlib
import os
import sys
from itertools import chain, pairwise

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

# Imprint sequential ramp for marks (colored lines on the page), (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
NUM_BINS = 3  # magnitude bins, weakest first, one ramp step each
ARROW_LONGEST = 1.08  # longest arrow, in grid spacings, so it clears its neighbours
PLOT_AREA_ASPECT = (
    1.057  # pygal's plot area is ~1.057x wider than tall; a wider x range gives both axes one pixel scale
)
HEAD_RATIO = 0.13
HEAD_MIN = 0.06  # head floor in data units (about 17 px), so short arrows keep a readable chevron
HEAD_MAX_SHARE = 0.5  # a head never exceeds half its arrow, so centre stubs stay stubs
HEAD_ANGLE = 0.55
STROKE_PX = 6
SPEED_UNIT = "m/s"

# Columns: set these to your table's column names
LONGITUDE = "Longitude (degrees)"  # role: x
LATITUDE = "Latitude (degrees)"  # role: y
WIND_U = "Eastward wind (u) (m/s)"  # role: u
WIND_V = "Northward wind (v) (m/s)"  # role: v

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

num_bins = NUM_BINS
bin_edges = np.linspace(0, np.nanmax(magnitude), num_bins + 1)
wind_labels = [f"Wind speed {lo:.1f}–{hi:.1f} {SPEED_UNIT}" for lo, hi in pairwise(bin_edges)]
bin_colors = [ramp_color(SEQ_MARKS, k / (num_bins - 1)) for k in range(num_bins)]

# Build each arrow as an isolated 9-item segment group, collected per bin
arrow_bins = [[] for _ in range(num_bins)]
for i in range(len(x_flat)):
    if not (magnitude[i] >= 0.01 and np.isfinite(x_flat[i] + y_flat[i])):  # skips missing values (NaN)
        continue
    x1, y1 = x_flat[i], y_flat[i]
    arrow_len = magnitude[i] * arrow_scale
    angle = np.arctan2(V[i], U[i])
    x2 = x1 + arrow_len * np.cos(angle)
    y2 = y1 + arrow_len * np.sin(angle)
    head_size = min(max(arrow_len * HEAD_RATIO, HEAD_MIN), arrow_len * HEAD_MAX_SHARE)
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
    colors=tuple(bin_colors),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=STROKE_PX,
)

# Solid strokes without end dots; tooltip values rounded to two decimals
chart = pygal.XY(
    style=custom_style,
    width=2400,
    height=2400,
    stroke=True,
    stroke_style={"width": STROKE_PX, "linecap": "butt", "linejoin": "miter"},
    show_dots=True,  # invisible hover targets: pygal hangs its tooltips on the dots
    dot_size=8,
    css=["file://style.css", "file://graph.css", "inline:.dot{fill-opacity:0 !important;stroke-opacity:0 !important}"],
    x_value_formatter=lambda v: f"{v:.2f}",
    value_formatter=lambda v: f"{v:.2f}",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=num_bins,
    title="quiver-basic · python · pygal · anyplot.ai",
    x_title=LONGITUDE,
    y_title=LATITUDE,
    show_x_guides=True,
    show_y_guides=True,
    range=(-axis_limit, axis_limit),
    xrange=(-axis_limit * PLOT_AREA_ASPECT, axis_limit * PLOT_AREA_ASPECT),
)

for label, series in zip(wind_labels, arrow_series, strict=True):
    if series:
        chart.add(label, series, allow_interruptions=True)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
