"""anyplot.ai
windrose-basic: Wind Rose Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import math
import os
import sys
from itertools import pairwise

import numpy as np
import pandas as pd


# Avoid import shadowing: remove script directory and cwd from path
_script_dir = os.path.dirname(os.path.abspath(__file__))
_cwd = os.getcwd()
sys.path = [p for p in sys.path if os.path.abspath(p) not in (_script_dir, _cwd, "")]

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Restore path for later operations
sys.path.insert(0, _cwd)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the speed bins are ordered, so they take steps of the imprint_seq marks ramp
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
# Compass sectors clockwise from north, each 45 degrees wide and centered on its bearing
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
# pygal's Radar places point 0 at the top and the rest counter-clockwise. A sector is drawn
# as an odd number of consecutive points holding one value, so it spans its full angular width
POINTS_PER_SECTOR = 21
SPEED_EDGES = [0, 5, 10, 15, np.inf]  # m/s
SPEED_LABELS = ["0-5 m/s", "5-10 m/s", "10-15 m/s", "15+ m/s"]

# Columns: set these to your table's column names
DIRECTION = "Wind direction (deg)"  # role: direction
SPEED = "Wind speed (m/s)"  # role: speed
FREQUENCY = "Frequency (%)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
np.random.seed(42)
n_observations = 8760  # ~1 year of hourly measurements
shares = [0.35, 0.25, 0.15, 0.25]
counts = [int(n_observations * share) for share in shares]

# Prevailing winds from SW (225 deg) and W (270 deg) with variation
directions = np.concatenate(
    [
        np.random.normal(225, 30, counts[0]),  # SW dominant
        np.random.normal(270, 25, counts[1]),  # W secondary
        np.random.normal(180, 40, counts[2]),  # S occasional
        np.random.uniform(0, 360, counts[3]),  # random variation
    ]
)
# Speeds from an exponential distribution per direction cluster
# (calm sectors decay faster, gustier sectors carry a longer tail)
speeds = np.concatenate(
    [
        np.random.exponential(6.0, counts[0]),  # SW: moderate-strong
        np.random.exponential(7.0, counts[1]),  # W: stronger, longer tail
        np.random.exponential(4.0, counts[2]),  # S: lighter
        np.random.exponential(3.0, counts[3]),  # others: light
    ]
)
df = pd.DataFrame({DIRECTION: directions % 360, SPEED: speeds})

# Plot
sector_width = 360 / len(COMPASS)
sector = ((df[DIRECTION] + sector_width / 2) % 360) // sector_width
speed_bin = pd.Series(np.searchsorted(SPEED_EDGES[1:-1], df[SPEED], side="right"), index=df.index).where(
    df[SPEED].notna()
)

# Frequency (% of all observations) per speed bin and sector
share = pd.crosstab(speed_bin, sector).reindex(
    index=range(len(SPEED_LABELS)), columns=range(len(COMPASS)), fill_value=0
)
share = share / share.to_numpy().sum() * 100
share.index = SPEED_LABELS

# Radar point k sits k steps counter-clockwise from north; it takes the value of the sector its bearing lies in
n_points = POINTS_PER_SECTOR * len(COMPASS)
point_bearing = (-np.arange(n_points) * 360 / n_points) % 360
point_sector = (((point_bearing + sector_width / 2) % 360) // sector_width).astype(int)
# Label only the middle point of each sector, which lies exactly on the compass bearing
direction_labels = [COMPASS[s] if k % POINTS_PER_SECTOR == 0 else "" for k, s in enumerate(point_sector)]

# Cumulative values (calmest bin innermost) for stacked rendering, one value per radar point
cumulative = share.cumsum().round(2)
by_point = cumulative.to_numpy()[:, point_sector]

# Round the radial max up to a clean multiple of 5 for a tidier axis
radial_max = math.ceil(np.nanmax(by_point) / 5) * 5

# Strongest bin is drawn first (outermost), so its color comes first
bin_colors = [ramp_color(SEQ_MARKS, i / (len(SPEED_LABELS) - 1)) for i in reversed(range(len(SPEED_LABELS)))]

# Custom style — sizing tuned for the 2400x2400 square canvas (see
# prompts/library/pygal.md "Sizing + Theme for 3200x1800 px"; same pixel
# area as the square format, so the same unitless values apply)
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=bin_colors,
    title_font_size=66,
    label_font_size=50,
    major_label_font_size=50,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=0.95,
    guide_stroke_width=1,
)

# Create radar chart (wind rose)
chart = pygal.Radar(
    width=2400,
    height=2400,
    style=custom_style,
    title="windrose-basic · python · pygal · anyplot.ai",
    y_title=FREQUENCY,
    show_legend=True,
    legend_at_bottom=False,
    legend_box_size=40,
    fill=True,
    stroke=True,
    show_dots=False,
    inner_radius=0.05,
    truncate_legend=-1,
    margin=90,
    spacing=30,
    show_y_guides=True,
    show_x_guides=False,
    range=(0, radial_max),
)

# Set direction labels
chart.x_labels = direction_labels
# Only the compass labels are major; pygal draws a spoke and a label for major labels alone
chart.x_labels_major = COMPASS
chart.show_minor_x_labels = False

# Add series from strongest to calmest (drawing order)
# This creates proper visual stacking with each layer visible
for i in reversed(range(len(SPEED_LABELS))):
    chart.add(SPEED_LABELS[i], by_point[i].tolist())

# Save outputs
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
