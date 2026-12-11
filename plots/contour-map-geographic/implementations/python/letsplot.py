"""anyplot.ai
contour-map-geographic: Contour Lines on Geographic Map
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-05-20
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
COAST_COLOR = IMPRINT_PALETTE[2]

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
    (40.5, -111.5, 1700, 1.8),  # Wasatch Range near Salt Lake City
    (39.0, -114.0, 1200, 1.8),  # Great Basin ranges
    (43.5, -110.5, 2100, 2.2),  # Teton area
    (37.5, -118.5, 2400, 2.0),  # Sierra Nevada
    (41.0, -106.5, 2000, 1.9),  # Rocky Mountains
]
elevation = 1200 + 60 * np.sin(lat_grid * 1.3) * np.cos(lon_grid * 0.9)  # gentle plateau relief
for peak_lat, peak_lon, peak_height, spread in peaks:
    distance_sq = (lat_grid - peak_lat) ** 2 + (lon_grid - peak_lon) ** 2
    elevation += peak_height * np.exp(-distance_sq / (2 * spread**2))

df = pd.DataFrame({LON: lon_grid.ravel(), LAT: lat_grid.ravel(), ELEVATION: elevation.ravel()})

# Basemap overlays: Pacific coastline, state borders, mountain ranges, reference cities
coast_df = pd.DataFrame(
    {
        LON: [-120, -120, -120, -120, -119.8, -119.5, -119.2, -118.8, -118.5, -118.2, -118],
        LAT: [35, 36, 37.5, 39, 40, 41, 42, 43, 43.8, 44.5, 45],
    }
)
border_segments = [  # CA/NV, NV/UT, ID/UT-WY, ID/OR
    {LON: [-120, -120, -117, -114], LAT: [42, 39, 36, 35]},
    {LON: [-114, -114], LAT: [35, 42]},
    {LON: [-111, -111], LAT: [41, 45]},
    {LON: [-117, -111], LAT: [45, 45]},
]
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
breaks = [
    float(v)
    for v in np.arange(math.floor(elev_min / CONTOUR_STEP) * CONTOUR_STEP, elev_max + CONTOUR_STEP, CONTOUR_STEP)
]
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
    + geom_contourf(aes(fill="..level.."), breaks=breaks)
    + geom_contour(breaks=breaks, color=CONTOUR_COLOR, size=0.45)
    + scale_fill_gradientn(colors=fill_colors, limits=[elev_min, elev_max], name=ELEVATION)
    + geom_path(data=coast_df, mapping=aes(x=LON, y=LAT), color=COAST_COLOR, size=2.0, inherit_aes=False)
)
for segment in border_segments:
    plot += geom_path(
        data=pd.DataFrame(segment),
        mapping=aes(x=LON, y=LAT),
        color=INK_SOFT,
        size=0.8,
        linetype="dashed",
        inherit_aes=False,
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
