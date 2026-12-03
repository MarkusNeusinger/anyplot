"""anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: letsplot 4.9.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-19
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

# Theme tokens and the Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
X_END, Y_END, PENNANT_ID = "xend", "yend", "pennant_id"  # derived barb columns
CALM_KNOTS = 2.5  # below this a station is calm: an open circle, no staff

LON = "Longitude (°E)"  # role: x
LAT = "Latitude (°N)"  # role: y
U_WIND = "u wind (kt)"  # role: u
V_WIND = "v wind (kt)"  # role: v

# Data
# Surface stations on a 8 x 6 grid over western Europe
rng = np.random.default_rng(42)
grid_lon, grid_lat = np.meshgrid(np.linspace(-10, 25, 8), np.linspace(35, 60, 6))
df = pd.DataFrame({LON: grid_lon.ravel(), LAT: grid_lat.ravel()})
df[U_WIND] = 15 * np.sin(np.radians(df[LON]) * 4) + rng.normal(0, 3, len(df))
df[V_WIND] = 10 * np.cos(np.radians(df[LAT]) * 3) + rng.normal(0, 3, len(df))
df.loc[[0, 5], [U_WIND, V_WIND]] = 0.5  # two calm stations
df.loc[[20, 21], [U_WIND, V_WIND]] = [45.0, 30.0]  # two ~54 kt stations: a pennant each

# Plot
# Barb geometry, sized from the station spacing so neighbours stay apart
spacing = df[LON].drop_duplicates().sort_values().diff().min()
staff_len = 0.75 * spacing
feather_gap = 0.16 * spacing
feather_len = 0.3 * spacing

segments = []
pennants = []
for lon, lat, u, v in zip(df[LON], df[LAT], df[U_WIND], df[V_WIND], strict=True):
    speed = np.hypot(u, v)
    if speed < CALM_KNOTS:
        continue
    angle = np.arctan2(-v, -u)  # staff points toward where the wind blows from
    along = np.array([np.cos(angle), np.sin(angle)])
    side = np.array([-along[1], along[0]])  # left of the staff, all barbs on one side
    origin = np.array([lon, lat])
    segments.append((*origin, *(origin + staff_len * along)))

    pos = staff_len - 0.03 * spacing
    remaining = speed
    while remaining >= 47.5 and pos > 0:  # pennant: 50 kt
        tip_base = origin + pos * along
        pennants.append([tip_base, tip_base + feather_len * side, origin + (pos - 1.5 * feather_gap) * along])
        remaining -= 50
        pos -= 1.5 * feather_gap
    while remaining >= 7.5 and pos > 0:  # full barb: 10 kt
        base = origin + pos * along
        segments.append((*base, *(base + feather_len * side)))
        remaining -= 10
        pos -= feather_gap
    if remaining >= CALM_KNOTS and pos > 0:  # half barb: 5 kt
        base = origin + pos * along
        segments.append((*base, *(base + 0.5 * feather_len * side)))

segment_df = pd.DataFrame(segments, columns=[LON, LAT, X_END, Y_END])
pennant_df = pd.DataFrame([(i, *pt) for i, tri in enumerate(pennants) for pt in tri], columns=[PENNANT_ID, LON, LAT])
speed = np.hypot(df[U_WIND], df[V_WIND])
calm_df = df[speed < CALM_KNOTS]
anchor_df = df[speed >= CALM_KNOTS]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=14),
    axis_text=element_text(color=INK_SOFT, size=11),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=18),
    plot_subtitle=element_text(color=INK_SOFT, size=12),
)

plot = (
    ggplot()
    + theme_minimal()
    + geom_segment(aes(x=LON, y=LAT, xend=X_END, yend=Y_END), data=segment_df, color=IMPRINT_PALETTE[0], size=0.9)
    + geom_polygon(
        aes(x=LON, y=LAT, group=PENNANT_ID),
        data=pennant_df,
        fill=IMPRINT_PALETTE[0],
        color=IMPRINT_PALETTE[0],
        size=0.4,
    )
    + geom_point(aes(x=LON, y=LAT), data=calm_df, shape=1, size=5, color=IMPRINT_PALETTE[0], stroke=1.2)
    + geom_point(aes(x=LON, y=LAT), data=anchor_df, size=1.6, color=IMPRINT_PALETTE[0])
    + labs(
        x=LON,
        y=LAT,
        title="windbarb-basic · python · letsplot · anyplot.ai",
        subtitle="Half barb = 5 kts | full barb = 10 kts | pennant (triangle) = 50 kts",
    )
    + coord_fixed(ratio=1)
    + scale_x_continuous(expand=[0.06, 0])
    + scale_y_continuous(expand=[0.06, 0])
    + anyplot_theme
)

# Save: a one-panel grid paints the whole canvas in the page colour
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
