"""anyplot.ai
contour-map-geographic: Contour Lines on Geographic Map
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-11
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_line,
    element_rect,
    element_text,
    geom_contour,
    geom_contourf,
    geom_label,
    geom_path,
    geom_point,
    gggrid,
    ggplot,
    ggsize,
    labs,
    scale_fill_gradientn,
    scale_linetype_manual,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
GRID_MINOR = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"
CONTOUR_COLOR = "rgba(26,26,23,0.75)" if THEME == "light" else "rgba(240,239,232,0.8)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# imprint_seq, fields stops: filled contours are colored cells that fill the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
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
CONTOUR_STEP = 500  # contour interval in metres
CITY_NUDGE = 0.45  # degrees of latitude between a city marker and its label

# Columns
LON = "lon"  # role: lon
LAT = "lat"  # role: lat
ELEVATION = "Elevation (m)"  # role: value

# Data: synthetic gridded elevation for the western US; replace with your own table of lon, lat, value
np.random.seed(42)
lat_axis = np.linspace(35, 45, 50)
lon_axis = np.linspace(-120, -105, 60)
lon_grid, lat_grid = np.meshgrid(lon_axis, lat_axis)

peaks = [  # (lat, lon, height above the plateau in m, spread in degrees)
    (40.5, -110.4, 1700, 0.9),  # Wasatch Range east of Salt Lake City
    (39.0, -114.8, 1200, 1.2),  # Great Basin ranges
    (43.8, -110.3, 2100, 1.6),  # Teton area
    (37.2, -118.7, 2400, 1.3),  # Sierra Nevada
    (41.0, -106.5, 2000, 1.7),  # Rocky Mountains
    (36.2, -115.1, -600, 1.6),  # Mojave basin around Las Vegas
    (40.76, -111.9, -400, 0.8),  # Salt Lake valley
]
elevation = 1200 + 60 * np.sin(lat_grid * 1.3) * np.cos(lon_grid * 0.9)  # gentle plateau relief
for peak_lat, peak_lon, peak_height, spread in peaks:
    distance_sq = (lat_grid - peak_lat) ** 2 + (lon_grid - peak_lon) ** 2
    elevation += peak_height * np.exp(-distance_sq / (2 * spread**2))

df = pd.DataFrame({LON: lon_grid.ravel(), LAT: lat_grid.ravel(), ELEVATION: elevation.ravel()})

# Basemap overlays: state borders, mountain ranges, reference cities
STATE_BORDER = "State border"
# State borders from the US Census Bureau's cartographic boundary file of the states (20m),
# clipped to the map; one polyline of (lon, lat) per stretch of border
border_runs = [
    [
        (-120.69, 41.99),
        (-120.5, 41.99),
        (-120.18, 41.99),
        (-120.0, 41.99),
        (-120.0, 41.87),
        (-120.0, 41.62),
        (-120.0, 41.18),
        (-120.0, 40.87),
        (-120.0, 40.72),
        (-120.0, 40.32),
        (-120.0, 40.13),
        (-120.0, 39.96),
        (-120.0, 39.72),
        (-120.0, 39.54),
        (-120.0, 39.45),
        (-120.0, 39.32),
        (-120.01, 39.29),
        (-120.0, 39.17),
        (-120.0, 39.11),
        (-120.0, 39.07),
        (-120.0, 39.0),
        (-119.9, 38.93),
        (-119.59, 38.71),
        (-119.33, 38.54),
        (-119.28, 38.5),
        (-119.16, 38.41),
        (-118.95, 38.27),
        (-118.5, 37.95),
        (-118.43, 37.9),
        (-118.02, 37.6),
        (-117.83, 37.46),
        (-117.68, 37.35),
        (-117.24, 37.03),
        (-117.17, 36.97),
        (-117.0, 36.85),
        (-116.49, 36.46),
        (-116.38, 36.37),
        (-116.09, 36.16),
        (-115.89, 36.0),
        (-115.85, 35.96),
        (-115.65, 35.81),
        (-115.4, 35.62),
        (-115.3, 35.54),
        (-115.16, 35.42),
        (-115.04, 35.33),
        (-114.95, 35.26),
        (-114.8, 35.14),
        (-114.63, 35.0),
        (-114.63, 34.94),
        (-114.63, 34.87),
        (-114.58, 34.82),
        (-114.49, 34.72),
        (-114.47, 34.69),
        (-114.42, 34.58),
        (-114.38, 34.52),
        (-114.38, 34.45),
        (-114.34, 34.45),
        (-114.26, 34.4),
        (-114.17, 34.34),
    ],
    [
        (-116.46, 45.62),
        (-116.5, 45.57),
        (-116.59, 45.44),
        (-116.67, 45.31),
        (-116.69, 45.27),
        (-116.7, 45.25),
        (-116.75, 45.11),
        (-116.78, 45.08),
        (-116.84, 45.03),
        (-116.86, 44.98),
        (-116.83, 44.93),
        (-116.87, 44.87),
        (-116.89, 44.84),
        (-116.93, 44.79),
        (-117.01, 44.76),
        (-117.06, 44.73),
        (-117.09, 44.65),
        (-117.14, 44.56),
        (-117.17, 44.52),
        (-117.23, 44.48),
        (-117.22, 44.43),
        (-117.24, 44.39),
        (-117.22, 44.36),
        (-117.19, 44.33),
        (-117.21, 44.3),
        (-117.22, 44.29),
        (-117.17, 44.26),
        (-117.12, 44.28),
        (-117.06, 44.24),
        (-116.97, 44.24),
        (-116.97, 44.19),
        (-116.9, 44.18),
        (-116.9, 44.15),
        (-116.98, 44.09),
        (-116.94, 44.03),
        (-116.96, 43.98),
        (-116.98, 43.9),
        (-116.99, 43.88),
        (-117.02, 43.82),
        (-117.03, 43.68),
        (-117.03, 43.6),
        (-117.03, 43.03),
        (-117.03, 42.81),
        (-117.03, 42.38),
        (-117.03, 42.0),
        (-117.2, 42.0),
        (-117.4, 42.0),
        (-117.62, 42.0),
        (-117.87, 42.0),
        (-118.2, 42.0),
        (-118.5, 42.0),
        (-118.78, 41.99),
        (-119.0, 41.99),
        (-119.21, 41.99),
        (-119.32, 41.99),
        (-119.36, 41.99),
        (-119.73, 42.0),
        (-120.0, 41.99),
    ],
    [
        (-114.54, 45.61),
        (-114.52, 45.59),
        (-114.51, 45.56),
        (-114.46, 45.54),
        (-114.37, 45.49),
        (-114.28, 45.48),
        (-114.25, 45.54),
        (-114.19, 45.55),
        (-114.08, 45.6),
    ],
    [
        (-113.81, 45.6),
        (-113.8, 45.52),
        (-113.76, 45.48),
        (-113.76, 45.43),
        (-113.73, 45.39),
        (-113.74, 45.33),
        (-113.65, 45.23),
        (-113.57, 45.13),
        (-113.51, 45.1),
        (-113.45, 45.06),
        (-113.44, 45.01),
        (-113.45, 44.95),
        (-113.47, 44.91),
        (-113.42, 44.84),
        (-113.38, 44.83),
        (-113.3, 44.8),
        (-113.25, 44.82),
        (-113.13, 44.76),
        (-113.1, 44.71),
        (-113.05, 44.63),
        (-113.06, 44.58),
        (-113.01, 44.52),
        (-113.01, 44.47),
        (-112.95, 44.42),
        (-112.88, 44.38),
        (-112.83, 44.41),
        (-112.82, 44.41),
        (-112.83, 44.44),
        (-112.74, 44.5),
        (-112.71, 44.5),
        (-112.6, 44.49),
        (-112.47, 44.48),
        (-112.39, 44.45),
        (-112.36, 44.53),
        (-112.29, 44.57),
        (-112.22, 44.54),
        (-112.13, 44.53),
        (-112.03, 44.54),
        (-111.87, 44.56),
        (-111.81, 44.51),
        (-111.7, 44.56),
        (-111.62, 44.56),
        (-111.56, 44.56),
        (-111.52, 44.58),
        (-111.47, 44.68),
        (-111.46, 44.7),
        (-111.44, 44.72),
        (-111.39, 44.76),
        (-111.38, 44.75),
        (-111.32, 44.72),
        (-111.27, 44.67),
        (-111.22, 44.62),
        (-111.2, 44.58),
        (-111.14, 44.54),
        (-111.12, 44.49),
        (-111.05, 44.47),
        (-111.05, 44.37),
        (-111.05, 44.11),
        (-111.05, 43.98),
        (-111.05, 43.91),
        (-111.05, 43.69),
        (-111.05, 43.5),
        (-111.04, 43.32),
        (-111.04, 43.07),
        (-111.04, 43.02),
        (-111.04, 42.96),
        (-111.04, 42.72),
        (-111.05, 42.51),
        (-111.05, 42.35),
        (-111.05, 42.0),
        (-111.37, 42.0),
        (-111.47, 42.0),
        (-111.51, 42.0),
        (-111.75, 42.0),
        (-112.11, 42.0),
        (-112.16, 42.0),
        (-112.26, 42.0),
        (-112.65, 42.0),
        (-113.0, 42.0),
        (-113.25, 42.0),
        (-113.5, 41.99),
        (-113.82, 41.99),
        (-114.04, 41.99),
        (-114.28, 41.99),
        (-114.6, 41.99),
        (-114.9, 42.0),
        (-115.04, 42.0),
        (-115.31, 42.0),
        (-115.63, 42.0),
        (-115.87, 42.0),
        (-116.33, 42.0),
        (-116.63, 42.0),
        (-117.02, 42.0),
        (-117.03, 42.0),
    ],
    [
        (-104.06, 45.0),
        (-105.03, 45.0),
        (-105.04, 45.0),
        (-105.08, 45.0),
        (-105.85, 45.0),
        (-106.02, 45.0),
        (-106.26, 44.99),
        (-106.89, 45.0),
        (-107.35, 45.0),
        (-107.91, 45.0),
        (-108.0, 45.0),
        (-108.25, 45.0),
        (-108.5, 45.0),
        (-108.62, 45.0),
        (-109.06, 45.0),
        (-109.1, 45.01),
        (-109.57, 45.0),
        (-109.8, 45.0),
        (-110.0, 45.0),
        (-110.32, 45.0),
        (-110.71, 44.99),
        (-110.79, 45.0),
        (-111.04, 45.0),
        (-111.06, 44.87),
        (-111.06, 44.73),
        (-111.06, 44.67),
        (-111.06, 44.62),
        (-111.05, 44.47),
    ],
    [
        (-114.04, 41.99),
        (-114.04, 41.75),
        (-114.04, 41.49),
        (-114.04, 41.21),
        (-114.04, 41.0),
        (-114.04, 40.73),
        (-114.05, 40.5),
        (-114.05, 40.4),
        (-114.05, 40.12),
        (-114.05, 40.1),
        (-114.05, 39.91),
        (-114.05, 39.79),
        (-114.05, 39.54),
        (-114.05, 39.5),
        (-114.05, 39.01),
        (-114.05, 38.88),
        (-114.05, 38.68),
        (-114.05, 38.57),
        (-114.05, 38.4),
        (-114.05, 38.25),
        (-114.05, 38.15),
        (-114.05, 37.88),
        (-114.05, 37.75),
        (-114.05, 37.6),
        (-114.05, 37.49),
        (-114.05, 37.28),
        (-114.05, 37.09),
        (-114.05, 37.0),
        (-114.05, 36.84),
        (-114.05, 36.6),
        (-114.05, 36.33),
        (-114.05, 36.27),
        (-114.05, 36.19),
        (-114.1, 36.12),
        (-114.14, 36.05),
        (-114.15, 36.02),
        (-114.21, 36.02),
        (-114.27, 36.04),
        (-114.32, 36.06),
        (-114.34, 36.11),
        (-114.37, 36.14),
        (-114.42, 36.15),
        (-114.45, 36.13),
        (-114.49, 36.13),
        (-114.51, 36.15),
        (-114.57, 36.15),
        (-114.63, 36.14),
        (-114.67, 36.12),
        (-114.74, 36.1),
        (-114.74, 36.07),
        (-114.74, 36.01),
        (-114.73, 35.94),
        (-114.7, 35.9),
        (-114.67, 35.87),
        (-114.7, 35.81),
        (-114.7, 35.73),
        (-114.69, 35.65),
        (-114.65, 35.61),
        (-114.66, 35.59),
        (-114.66, 35.52),
        (-114.66, 35.45),
        (-114.63, 35.41),
        (-114.59, 35.26),
        (-114.57, 35.14),
        (-114.6, 35.12),
        (-114.62, 35.12),
        (-114.63, 35.07),
        (-114.63, 35.0),
    ],
    [
        (-109.06, 38.5),
        (-109.05, 39.13),
        (-109.05, 39.37),
        (-109.05, 39.5),
        (-109.05, 39.66),
        (-109.05, 39.87),
        (-109.05, 40.18),
        (-109.05, 40.22),
        (-109.05, 40.65),
        (-109.05, 40.66),
        (-109.05, 40.83),
        (-109.05, 41.0),
        (-108.25, 41.0),
        (-107.92, 41.0),
        (-107.37, 41.0),
        (-107.32, 41.0),
        (-106.86, 41.0),
        (-106.32, 41.0),
        (-106.22, 41.0),
        (-106.19, 41.0),
        (-105.28, 41.0),
        (-104.94, 41.0),
        (-104.86, 41.0),
        (-104.5, 41.0),
        (-104.05, 41.0),
    ],
    [
        (-104.34, 36.99),
        (-104.73, 36.99),
        (-105.12, 37.0),
        (-105.16, 37.0),
        (-105.22, 37.0),
        (-105.25, 37.0),
        (-105.42, 37.0),
        (-105.53, 37.0),
        (-105.72, 37.0),
        (-106.0, 37.0),
        (-106.01, 37.0),
        (-106.34, 36.99),
        (-106.48, 36.99),
        (-106.87, 36.99),
        (-106.88, 37.0),
        (-107.42, 37.0),
        (-107.48, 37.0),
        (-108.0, 37.0),
        (-108.38, 37.0),
        (-108.62, 37.0),
        (-109.05, 37.0),
        (-109.04, 37.48),
        (-109.04, 37.88),
        (-109.04, 38.15),
        (-109.04, 38.16),
        (-109.06, 38.28),
        (-109.06, 38.5),
    ],
    [
        (-111.05, 42.0),
        (-111.05, 41.58),
        (-111.05, 41.57),
        (-111.05, 41.36),
        (-111.05, 41.25),
        (-111.05, 41.0),
        (-110.87, 41.0),
        (-110.54, 41.0),
        (-110.12, 41.0),
        (-110.05, 41.0),
        (-110.0, 41.0),
        (-109.72, 41.0),
        (-109.25, 41.0),
        (-109.05, 41.0),
    ],
    [
        (-109.05, 37.0),
        (-109.5, 37.0),
        (-110.0, 37.0),
        (-110.47, 37.0),
        (-110.75, 37.0),
        (-111.07, 37.0),
        (-111.25, 37.0),
        (-111.28, 37.0),
        (-111.41, 37.0),
        (-112.36, 37.0),
        (-112.54, 37.0),
        (-112.55, 37.0),
        (-112.83, 37.0),
        (-112.9, 37.0),
        (-112.97, 37.0),
        (-113.97, 37.0),
        (-114.05, 37.0),
    ],
    [
        (-109.05, 33.88),
        (-109.05, 34.52),
        (-109.05, 34.58),
        (-109.05, 34.96),
        (-109.05, 35.18),
        (-109.05, 35.36),
        (-109.05, 35.61),
        (-109.05, 35.88),
        (-109.05, 36.0),
        (-109.05, 36.12),
        (-109.05, 36.87),
        (-109.05, 37.0),
    ],
]
border_df = pd.DataFrame(
    [{LON: lon, LAT: lat, "segment": i, "kind": STATE_BORDER} for i, run in enumerate(border_runs) for lon, lat in run]
)
range_labels = pd.DataFrame(
    {
        LON: [-118.4, -111.0, -109.4, -106.4],
        LAT: [36.3, 39.4, 44.3, 40.0],
        "label": ["Sierra Nevada", "Wasatch Range", "Teton Range", "Rocky Mts."],
    }
)
cities = pd.DataFrame(
    {
        LON: [-119.81, -115.14, -111.89, -116.20],
        LAT: [39.53, 36.18, 40.76, 43.62],
        "label": ["Reno", "Las Vegas", "SLC", "Boise"],
    }
)

# Plot: reads only df and the constants above
lon_min, lon_max = df[LON].min(), df[LON].max()
lat_min, lat_max = df[LAT].min(), df[LAT].max()
elev_min, elev_max = df[ELEVATION].min(), df[ELEVATION].max()
levels = np.arange(math.ceil(elev_min / CONTOUR_STEP) * CONTOUR_STEP, elev_max, CONTOUR_STEP)
fill_colors = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Contour labels: for each level, the grid point nearest that isoline that sits farthest from
# the labels placed so far and from every place name, away from the map edge
keep_out = pd.concat([range_labels[[LON, LAT]], cities[[LON, LAT]]]).to_numpy()
placed = []
label_rows = []
margin_lon = (lon_max - lon_min) * 0.06
margin_lat = (lat_max - lat_min) * 0.06
inside = (
    (df[LON] > lon_min + margin_lon)
    & (df[LON] < lon_max - margin_lon)
    & (df[LAT] > lat_min + margin_lat)
    & (df[LAT] < lat_max - margin_lat)
).to_numpy()
points = df[[LON, LAT]].to_numpy()
for level in levels:
    near = inside & (np.abs(df[ELEVATION].to_numpy() - level) < 18)
    if not near.any():
        continue
    cand = points[near]
    clearance = np.min(
        np.hypot((cand[:, None, 0] - keep_out[None, :, 0]) * 0.77, cand[:, None, 1] - keep_out[None, :, 1]), axis=1
    )
    if placed:
        placed_xy = np.array(placed)
        spread = np.min(
            np.hypot(cand[:, None, 0] - placed_xy[None, :, 0], cand[:, None, 1] - placed_xy[None, :, 1]), axis=1
        )
        clearance = np.minimum(clearance, spread)
    best = cand[np.argmax(clearance)]
    if clearance.max() < 1.2:
        continue
    placed.append(tuple(best))
    label_rows.append({LON: best[0], LAT: best[1], "label": f"{int(level)} m"})
label_df = pd.DataFrame(label_rows, columns=[LON, LAT, "label"])

plot = (
    ggplot(df, aes(x=LON, y=LAT, z=ELEVATION))
    + geom_contourf(aes(fill="..level.."), breaks=levels.tolist())
    + geom_contour(breaks=levels.tolist(), color=CONTOUR_COLOR, size=0.45)
    + scale_fill_gradientn(colors=fill_colors, limits=[elev_min, elev_max], name=ELEVATION)
    + geom_path(
        data=border_df,
        mapping=aes(x=LON, y=LAT, group="segment", linetype="kind"),
        color=INK_SOFT,
        size=0.8,
        inherit_aes=False,
    )
    + scale_linetype_manual(values=["dashed"], name="")
)

plaque = {"fill": ELEVATED_BG, "color": INK, "label_size": 0, "label_padding": 0.15, "inherit_aes": False}
plot += geom_label(data=label_df, mapping=aes(x=LON, y=LAT, label="label"), size=6, fontface="bold", **plaque)
plot += geom_label(data=range_labels, mapping=aes(x=LON, y=LAT, label="label"), size=7, fontface="italic", **plaque)
plot += geom_point(
    data=cities, mapping=aes(x=LON, y=LAT), color=INK, fill=ELEVATED_BG, size=4, shape=21, stroke=1.5, inherit_aes=False
)
city_labels = cities.assign(**{LAT: cities[LAT] + CITY_NUDGE, LON: cities[LON].clip(lower=lon_min + 1.0)})
plot += geom_label(data=city_labels, mapping=aes(x=LON, y=LAT, label="label"), size=7, fontface="bold", **plaque)

# Style
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_line(color=GRID_MINOR, size=0.2),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=12),
    legend_position="bottom",
)

# Geographic aspect correction at the map's mean latitude
geo_ratio = 1.0 / np.cos(np.radians((lat_min + lat_max) / 2))

plot = (
    plot
    + labs(title="contour-map-geographic · python · letsplot · anyplot.ai", x="Longitude (°E)", y="Latitude (°N)")
    + coord_fixed(ratio=geo_ratio, xlim=[lon_min, lon_max], ylim=[lat_min, lat_max])
    + anyplot_theme
)

# The one-panel grid paints the canvas around the fixed-aspect plot
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
