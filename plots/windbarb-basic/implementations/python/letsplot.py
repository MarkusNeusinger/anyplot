""" anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_polygon,
    geom_segment,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: single series, position 1
BRAND = "#009E73"

# Constants
CALM_KNOTS = 2.5  # below this a station is calm: open circle, no staff
PENNANT_KNOTS = 50
FULL_KNOTS = 10
HALF_KNOTS = 5
STAFF_SHARE = 0.46  # staff length as a share of the station spacing, so neighbours stay clear
FEATHER_SHARE = 0.39  # full barb length as a share of the staff
GAP_SHARE = 0.13  # distance between feathers along the staff, as a share of the staff
PANEL_ASPECT = 2.1  # width / height of the space the 800 x 450 canvas leaves for the panel

# Columns: set these to your table's column names
LON = "Longitude (°E)"  # role: x
LAT = "Latitude (°N)"  # role: y
U = "Zonal wind u (kt)"  # role: u
V = "Meridional wind v (kt)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("winds.csv")
rng = np.random.default_rng(42)
lon_grid, lat_grid = np.meshgrid(np.linspace(0, 45, 10), np.linspace(35, 60, 6))
lon = lon_grid.flatten()
lat = lat_grid.flatten()
u = 14 * np.sin(lon / 9) + rng.normal(0, 3, len(lon))
v = 10 * np.cos(lat / 6) + rng.normal(0, 3, len(lat))
u[[0, 9]], v[[0, 9]] = 0.5, 0.5  # two calm stations
u[[24, 25]], v[[24, 25]] = 45.0, 30.0  # two stations of about 54 kt: a pennant plus a half barb
df = pd.DataFrame({LON: lon, LAT: lat, U: u, V: v})

# Plot: reads only df and the constants above
speed = np.hypot(df[U], df[V]).to_numpy()
# Station spacing from the axes that have more than one station position (1 for a single station)
spacing = min(
    (np.ptp(df[axis].unique()) / (df[axis].nunique() - 1) for axis in (LON, LAT) if df[axis].nunique() > 1), default=1.0
)
STAFF_LENGTH = STAFF_SHARE * spacing
FEATHER_LENGTH = FEATHER_SHARE * STAFF_LENGTH
FEATHER_GAP = GAP_SHARE * STAFF_LENGTH
# Direction the wind blows from: the staff points upwind
angle = np.arctan2(-df[V], -df[U]).to_numpy()

segments = []
pennants = []
for i in np.flatnonzero(speed >= CALM_KNOTS):
    cos_a, sin_a = np.cos(angle[i]), np.sin(angle[i])
    # Feathers on the left of the staff looking downwind, as in the Northern Hemisphere:
    # the north side for a westerly wind, the west side for a southerly one
    perp_cos, perp_sin = np.cos(angle[i] - np.pi / 2), np.sin(angle[i] - np.pi / 2)
    x0, y0 = df[LON].iat[i], df[LAT].iat[i]

    # Staff
    segments.append((x0, y0, x0 + STAFF_LENGTH * cos_a, y0 + STAFF_LENGTH * sin_a))

    remaining = speed[i]
    position = STAFF_LENGTH

    # Pennants: 50 kt each, filled triangles at the tip of the staff
    while remaining >= PENNANT_KNOTS - HALF_KNOTS / 2 and position > 2 * FEATHER_GAP:
        tip = (x0 + position * cos_a, y0 + position * sin_a)
        base = (x0 + (position - 2 * FEATHER_GAP) * cos_a, y0 + (position - 2 * FEATHER_GAP) * sin_a)
        point = (tip[0] + FEATHER_LENGTH * perp_cos, tip[1] + FEATHER_LENGTH * perp_sin)
        pennants.extend((len(pennants) // 3, *corner) for corner in (tip, point, base))
        remaining -= PENNANT_KNOTS
        position -= 2 * FEATHER_GAP

    # Full barbs: 10 kt each
    while remaining >= FULL_KNOTS - HALF_KNOTS / 2 and position > FEATHER_GAP:
        bx, by = x0 + position * cos_a, y0 + position * sin_a
        segments.append((bx, by, bx + FEATHER_LENGTH * perp_cos, by + FEATHER_LENGTH * perp_sin))
        remaining -= FULL_KNOTS
        position -= FEATHER_GAP

    # Half barb: 5 kt, half the feather length
    if remaining >= HALF_KNOTS / 2:
        bx, by = x0 + position * cos_a, y0 + position * sin_a
        segments.append((bx, by, bx + FEATHER_LENGTH / 2 * perp_cos, by + FEATHER_LENGTH / 2 * perp_sin))

segment_df = pd.DataFrame(segments, columns=["x", "y", "xend", "yend"])
pennant_df = pd.DataFrame(pennants, columns=["pennant", "x", "y"])
pennant_df["pennant"] = pennant_df["pennant"].astype(str)
calm_df = pd.DataFrame({"x": df[LON][speed < CALM_KNOTS], "y": df[LAT][speed < CALM_KNOTS]})
station_df = pd.DataFrame({"x": df[LON][speed >= CALM_KNOTS], "y": df[LAT][speed >= CALM_KNOTS]})

# A map fills the panel through its span: widen the x range around the data until the
# equal-axis panel has the shape of the space the landscape canvas leaves for it
margin = STAFF_LENGTH * 1.3
ylim = (df[LAT].min() - margin, df[LAT].max() + margin)
x_center = (df[LON].min() + df[LON].max()) / 2
x_half = max((df[LON].max() - df[LON].min()) / 2 + margin, PANEL_ASPECT * (ylim[1] - ylim[0]) / 2)
xlim = (x_center - x_half, x_center + x_half)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID_COLOR, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16),
    plot_subtitle=element_text(color=INK_SOFT, size=11),
)

plot = (
    ggplot()
    + theme_minimal()
    + anyplot_theme
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=segment_df, color=BRAND, size=1.0)
    + geom_polygon(aes(x="x", y="y", group="pennant"), data=pennant_df, fill=BRAND, color=BRAND, size=0.5)
    + geom_point(aes(x="x", y="y"), data=calm_df, shape=1, size=6, color=BRAND, stroke=1.5)
    + geom_point(aes(x="x", y="y"), data=station_df, size=2, color=BRAND)
    + labs(
        x=LON,
        y=LAT,
        title="windbarb-basic · python · letsplot · anyplot.ai",
        subtitle="Half barb = 5 kt  |  full barb = 10 kt  |  pennant (triangle) = 50 kt  |  open circle = calm",
    )
    + coord_fixed(ratio=1, xlim=xlim, ylim=ylim)
    + scale_x_continuous(expand=[0, 0])
    + scale_y_continuous(expand=[0, 0])
)

# The one-panel grid paints the whole canvas with the page colour around the fixed-aspect panel
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
