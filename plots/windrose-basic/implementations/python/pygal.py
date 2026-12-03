"""anyplot.ai
windrose-basic: Wind Rose Chart
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import math
import os
import sys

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

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Compass sectors clockwise from north, each 45 degrees wide and centered on its bearing
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
# pygal's Radar places category 0 at the top and the rest counter-clockwise, so the
# spokes are listed N, NW, W, ... for the rendered picture to match true compass bearing
RADAR_ORDER = [0, *range(len(COMPASS) - 1, 0, -1)]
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

# Frequency (% of all observations) per speed bin and sector, spokes in pygal's order
share = pd.crosstab(speed_bin, sector).reindex(
    index=range(len(SPEED_LABELS)), columns=range(len(COMPASS)), fill_value=0
)
share = share.loc[:, RADAR_ORDER] / share.to_numpy().sum() * 100
share.index = SPEED_LABELS
direction_labels = [COMPASS[i] for i in RADAR_ORDER]

# Cumulative values (calmest bin innermost) for stacked rendering
cumulative = share.cumsum().round(2)

# Round the radial max up to a clean multiple of 5 for a tidier axis
radial_max = math.ceil(np.nanmax(cumulative.to_numpy()) / 5) * 5

# Custom style — sizing tuned for the 2400x2400 square canvas (see
# prompts/library/pygal.md "Sizing + Theme for 3200x1800 px"; same pixel
# area as the square format, so the same unitless values apply)
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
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

# Add series from strongest to calmest (drawing order)
# This creates proper visual stacking with each layer visible
for label in reversed(SPEED_LABELS):
    chart.add(str(label), cumulative.loc[label].tolist())

# Save outputs
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
