""" anyplot.ai
heatmap-geographic: Geographic Heatmap for Spatial Density
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.path import Path
from scipy.ndimage import gaussian_filter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
GRID_RESOLUTION = 240  # cells along the longer side of the grid
SIGMA_KM = 28  # Gaussian smoothing radius of the local average
FULL_OPACITY_SHARE = 0.6  # sensor density (share of the peak) at which the layer is fully opaque
MAX_OPACITY = 0.9
KM_PER_DEGREE = 111.2  # length of one degree of latitude
# Simplified California outline (lon, lat): Pacific coast, then the eastern border back north
COAST = [
    (-124.2, 41.9),
    (-124.4, 40.4),
    (-123.8, 39.4),
    (-123.0, 38.3),
    (-122.5, 37.8),
    (-122.4, 37.2),
    (-121.9, 36.6),
    (-121.3, 35.7),
    (-120.7, 35.1),
    (-120.6, 34.5),
    (-119.3, 34.3),
    (-118.5, 34.0),
    (-118.4, 33.8),
    (-117.9, 33.6),
    (-117.3, 33.0),
    (-117.1, 32.55),
]
BORDER = [
    (-117.1, 32.55),
    (-114.7, 32.7),
    (-114.5, 33.9),
    (-114.7, 35.0),
    (-120.0, 39.0),
    (-120.0, 42.0),
    (-124.2, 41.9),
]

# Columns: set these to your table's column names
LATITUDE = "Latitude"  # role: latitude
LONGITUDE = "Longitude"  # role: longitude
AQI = "Air Quality Index"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sensors.csv")
rng = np.random.default_rng(42)
n_per_center = 167
land = Path(COAST + BORDER)  # the sensors stand inside the drawn outline
centers = [  # (lat, lon, lat spread, lon spread, typical AQI)
    (36.5, -121.5, 0.8, 0.5, 50),  # central coast
    (34.0, -118.0, 0.6, 0.7, 105),  # inland of Los Angeles
    (38.5, -122.5, 0.5, 0.4, 75),  # north of San Francisco
]
parts = []
for lat, lon, lat_sd, lon_sd, level in centers:
    candidates = np.column_stack([rng.normal(lon, lon_sd, 6 * n_per_center), rng.normal(lat, lat_sd, 6 * n_per_center)])
    on_land = candidates[land.contains_points(candidates)][:n_per_center]
    aqi = np.clip(rng.normal(level, 14, len(on_land)), 5, 150)
    parts.append(pd.DataFrame({LATITUDE: on_land[:, 1], LONGITUDE: on_land[:, 0], AQI: aqi}))
df = pd.concat(parts, ignore_index=True)

# Plot: reads only df and the constants above
lon_min, lon_max = -125.0, -114.0  # map extent (California)
lat_min, lat_max = 32.5, 42.0
km_per_lon_degree = KM_PER_DEGREE * np.cos(np.radians((lat_min + lat_max) / 2))

# Local average of the AQI (Gaussian-weighted mean of the sensors) and the sensor density beside it
cell = (lat_max - lat_min) / GRID_RESOLUTION  # grid cell in degrees of latitude
lat_edges = np.linspace(lat_min, lat_max, GRID_RESOLUTION + 1)
lon_edges = np.arange(
    lon_min, lon_max + cell * KM_PER_DEGREE / km_per_lon_degree, cell * KM_PER_DEGREE / km_per_lon_degree
)
sigma_cells = (SIGMA_KM / KM_PER_DEGREE / cell, SIGMA_KM / km_per_lon_degree / (lon_edges[1] - lon_edges[0]))
count, _, _ = np.histogram2d(df[LATITUDE], df[LONGITUDE], bins=[lat_edges, lon_edges])
total, _, _ = np.histogram2d(df[LATITUDE], df[LONGITUDE], bins=[lat_edges, lon_edges], weights=df[AQI])
density = gaussian_filter(count, sigma_cells)
local_average = gaussian_filter(total, sigma_cells) / np.maximum(density, 1e-12)

# Colour from the local average; opacity rises with the sensor density, so the layer fades out where no sensor is near
core = density > 0.5 * density.max()
vmin = np.floor(local_average[core].min() / 10) * 10 - 10
vmax = np.ceil(local_average[core].max() / 10) * 10
norm = Normalize(vmin=vmin, vmax=vmax)
rgba = imprint_seq(norm(local_average))
share = np.clip(density / (FULL_OPACITY_SHARE * density.max()), 0, 1)
rgba[..., 3] = MAX_OPACITY * share**2 * (3 - 2 * share)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.imshow(
    rgba,
    extent=[lon_edges[0], lon_edges[-1], lat_min, lat_max],
    origin="lower",
    aspect="auto",
    interpolation="bilinear",
    zorder=2,
)

coast_x, coast_y = zip(*COAST, strict=True)
border_x, border_y = zip(*BORDER, strict=True)
ax.plot(coast_x, coast_y, color=INK_SOFT, linewidth=1.4, label="Coastline", zorder=3)
ax.plot(border_x, border_y, color=INK_SOFT, linewidth=1.4, linestyle=(0, (4, 2)), label="State border", zorder=3)
ax.scatter(df[LONGITUDE], df[LATITUDE], s=5, color=INK, alpha=0.35, edgecolors="none", label="Sensor", zorder=4)

cbar = fig.colorbar(ScalarMappable(norm=norm, cmap=imprint_seq), ax=ax, shrink=0.8, pad=0.02)
cbar.set_label("Air Quality Index, local average", fontsize=10, color=INK)
cbar.set_ticks(np.arange(vmin, vmax + 1, 10))
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Style
ax.set_title("heatmap-geographic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(f"{LONGITUDE} (°)", fontsize=10, color=INK)
ax.set_ylabel(f"{LATITUDE} (°)", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(lon_min, lon_max)
ax.set_ylim(lat_min, lat_max)
ax.set_aspect(1 / np.cos(np.radians((lat_min + lat_max) / 2)))  # 1 km spans the same length east-west and north-south
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)
ax.grid(True, alpha=0.12, color=INK, linewidth=0.6, zorder=1)

leg = ax.legend(loc="lower left", fontsize=8)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.11, right=0.97, top=0.94, bottom=0.09)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
