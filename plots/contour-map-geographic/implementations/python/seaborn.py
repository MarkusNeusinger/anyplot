"""anyplot.ai
contour-map-geographic: Contour Lines on Geographic Map
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-10
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import patheffects
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
COAST = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging ramp for fields, page colour at the midpoint; warm anomalies red, cold blue
DIV_FIELDS = [(0.0, "#4467A3"), (0.5, PAGE_BG), (1.0, "#AE3030")]
imprint_div = LinearSegmentedColormap.from_list("imprint_div", DIV_FIELDS)

# Constants
LEVEL_STEP = 1.0  # contour interval in °C
FILL_STEP = 0.5  # filled band width in °C
ARCTIC_LATITUDE = 60  # boundary of the Arctic amplification zone

# Simplified world coastline polygons (major continents), longitude/latitude
WORLD_COASTLINES = [
    # North America
    [(-168, 66), (-141, 70), (-130, 70), (-120, 60), (-125, 50), (-125, 40), (-117, 33), (-105, 25), (-97, 26)]
    + [(-82, 25), (-81, 30), (-75, 35), (-70, 42), (-67, 45), (-60, 47), (-55, 52), (-60, 60), (-65, 68)]
    + [(-80, 70), (-100, 73), (-120, 75), (-145, 72), (-168, 66)],
    # South America
    [(-82, 10), (-77, 0), (-80, -5), (-70, -15), (-60, -5), (-50, 0), (-35, -5), (-40, -23), (-55, -35)]
    + [(-68, -55), (-75, -50), (-75, -40), (-70, -20), (-80, -5), (-82, 10)],
    # Europe
    [(-10, 36), (-10, 45), (-5, 48), (0, 52), (5, 55), (10, 58), (20, 60), (28, 70), (35, 70), (30, 60)]
    + [(25, 55), (20, 50), (15, 45), (20, 40), (25, 35), (35, 35), (28, 42), (20, 38), (10, 38), (-10, 36)],
    # Africa
    [(-17, 15), (-17, 28), (-5, 36), (10, 38), (20, 33), (35, 30), (45, 12), (52, 12), (45, 0), (42, -10)]
    + [(35, -25), (25, -34), (18, -35), (12, -20), (15, -5), (5, 5), (-10, 5), (-17, 15)],
    # Asia
    [(35, 30), (45, 42), (52, 45), (70, 42), (80, 30), (75, 15), (90, 22), (100, 15), (105, 22), (110, 5)]
    + [(120, 25), (130, 35), (140, 45), (145, 55), (135, 70), (100, 78), (70, 75), (50, 70), (30, 70)]
    + [(35, 50), (45, 45), (35, 30)],
    # Australia
    [(113, -22), (120, -18), (135, -12), (145, -15), (152, -25), (150, -38), (140, -38), (130, -33)]
    + [(115, -35), (113, -22)],
]

# Columns: set these to your table's column names
LON = "Longitude (°)"  # role: lon
LAT = "Latitude (°)"  # role: lat
ANOMALY = "Temperature Anomaly (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("anomaly.csv")
# Simulated gridded temperature anomaly with Arctic amplification, smooth large-scale structure
lon_axis = np.linspace(-180, 180, 73)
lat_axis = np.linspace(-70, 85, 32)
grid_lon, grid_lat = np.meshgrid(lon_axis, lat_axis)
amplification = 0.2 + 2.4 * (np.maximum(grid_lat, 0) / 90) ** 2 + 0.6 * (np.abs(np.minimum(grid_lat, 0)) / 90)
regional = 0.8 * np.sin(np.radians(grid_lon * 2)) * np.cos(np.radians(grid_lat * 1.5))
regional += 0.6 * np.cos(np.radians(grid_lon + 60)) * np.sin(np.radians(grid_lat * 2))
cold_pool = -1.8 * np.exp(-(((grid_lon + 30) / 25) ** 2 + ((grid_lat - 55) / 12) ** 2))
df = pd.DataFrame(
    {LON: grid_lon.ravel(), LAT: grid_lat.ravel(), ANOMALY: (amplification + regional + cold_pool).ravel()}
)

# Plot
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

fig, (ax_map, ax_zone) = plt.subplots(
    1, 2, figsize=(8, 4.5), dpi=400, gridspec_kw={"width_ratios": [4, 1], "wspace": 0.0}
)

values = df[ANOMALY].dropna()
low = np.floor(values.min() / FILL_STEP) * FILL_STEP
high = np.ceil(values.max() / FILL_STEP) * FILL_STEP
fill_levels = np.arange(low, high + FILL_STEP / 2, FILL_STEP)
line_levels = np.arange(np.ceil(low / LEVEL_STEP) * LEVEL_STEP, high + LEVEL_STEP / 2, LEVEL_STEP)
norm = TwoSlopeNorm(vmin=low, vcenter=0, vmax=high)

# Filled bands under the lines, then isolines with inline value labels
field = ax_map.tricontourf(df[LON], df[LAT], df[ANOMALY], levels=fill_levels, cmap=imprint_div, norm=norm, zorder=1)
lines = ax_map.tricontour(df[LON], df[LAT], df[ANOMALY], levels=line_levels, colors=INK, linewidths=0.9, zorder=3)
for label in ax_map.clabel(lines, inline=True, fontsize=8, fmt="%.0f°C", colors=INK):
    label.set_zorder(5)
    label.set_path_effects([patheffects.withStroke(linewidth=2.5, foreground=PAGE_BG)])

# Coastlines as outlines above the field, so the isolines stay visible over land
for coastline in WORLD_COASTLINES:
    ax_map.plot(*zip(*coastline, strict=True), color=COAST, linewidth=1.3, zorder=2)

ax_map.set_xlim(df[LON].min(), df[LON].max())
ax_map.set_ylim(df[LAT].min(), df[LAT].max())
ax_map.set_xlabel(LON, fontsize=10)
ax_map.set_ylabel(LAT, fontsize=10)
ax_map.tick_params(axis="both", labelsize=8)
sns.despine(ax=ax_map)

cbar = fig.colorbar(field, ax=ax_map, shrink=0.80, pad=0.015, aspect=30)
cbar.set_label(ANOMALY, fontsize=9, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Zonal mean profile, drawn in latitude order
zonal = df.groupby(LAT, as_index=False)[ANOMALY].mean()
sns.lineplot(data=zonal, x=ANOMALY, y=LAT, sort=False, ax=ax_zone, color=IMPRINT_PALETTE[0], linewidth=2.0)
ax_zone.fill_betweenx(zonal[LAT], 0, zonal[ANOMALY], where=(zonal[ANOMALY] > 0), color=IMPRINT_PALETTE[0], alpha=0.18)
ax_zone.axvline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.6)
ax_zone.axhline(ARCTIC_LATITUDE, color=INK_SOFT, linewidth=0.8, linestyle=":")
ax_zone.text(0.97, 0.82, "Arctic\nAmplification", transform=ax_zone.transAxes, fontsize=8, ha="right", va="top")

ax_zone.set_ylim(df[LAT].min(), df[LAT].max())
ax_zone.set_title("Zonal\nMean", fontsize=8, pad=4)
ax_zone.set_xlabel("Anomaly\n(°C)", fontsize=8)
ax_zone.set_ylabel("")
ax_zone.tick_params(axis="x", labelsize=8)
ax_zone.set_yticks([])
sns.despine(ax=ax_zone, left=True)

fig.suptitle(
    "Global Temperature Anomaly · contour-map-geographic · python · seaborn · anyplot.ai",
    fontsize=10,
    fontweight="bold",
    y=0.98,
)

fig.subplots_adjust(left=0.08, right=0.97, top=0.85, bottom=0.17)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
