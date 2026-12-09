"""anyplot.ai
scatter-map-geographic: Scatter Map with Geographic Points
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-18
"""

import json
import os
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LAND = "#E6E3D8" if THEME == "light" else "#262622"
COAST = "#B9B6A8" if THEME == "light" else "#3C3C36"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BASEMAP_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
)
GRATICULE_STEP = 30  # degrees between graticule lines

# Columns: set these to your table's column names
LATITUDE = "latitude"  # role: latitude
LONGITUDE = "longitude"  # role: longitude
HEIGHT = "Summit height (m)"  # role: size
KIND = "Volcano type"  # role: value
NAME = "volcano"  # role: label
MAP_X = "map_x"  # role: extra
MAP_Y = "map_y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("volcanoes.csv")
df = pd.DataFrame(
    {
        NAME: [
            "Fuji",
            "Mount Rainier",
            "Cotopaxi",
            "Kilimanjaro",
            "Etna",
            "Popocatépetl",
            "Mayon",
            "Ojos del Salado",
            "Klyuchevskaya Sopka",
            "Merapi",
            "Villarrica",
            "Mauna Loa",
            "Mauna Kea",
            "Piton de la Fournaise",
            "Erta Ale",
            "Fernandina",
            "Yellowstone",
            "Krakatau",
            "Santorini",
            "Campi Flegrei",
            "Pinatubo",
            "Toba",
            "Aso",
            "Taupō",
            "Hekla",
            "Tambora",
        ],
        LATITUDE: [
            35.36,
            46.85,
            -0.68,
            -3.07,
            37.75,
            19.02,
            13.26,
            -27.11,
            56.06,
            -7.54,
            -39.42,
            19.48,
            19.82,
            -21.24,
            13.60,
            -0.37,
            44.43,
            -6.10,
            36.40,
            40.83,
            15.13,
            2.68,
            32.88,
            -38.82,
            63.99,
            -8.25,
        ],
        LONGITUDE: [
            138.73,
            -121.76,
            -78.44,
            37.35,
            14.99,
            -98.62,
            123.69,
            -68.54,
            160.64,
            110.44,
            -71.93,
            -155.61,
            -155.47,
            55.71,
            40.67,
            -91.55,
            -110.67,
            105.42,
            25.40,
            14.14,
            120.35,
            98.88,
            131.10,
            176.00,
            -19.70,
            118.00,
        ],
        HEIGHT: [
            3776,
            4392,
            5897,
            5895,
            3357,
            5426,
            2462,
            6893,
            4754,
            2910,
            2847,
            4169,
            4207,
            2632,
            613,
            1476,
            2805,
            813,
            367,
            458,
            1486,
            2157,
            1592,
            760,
            1491,
            2850,
        ],
        KIND: [
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Stratovolcano",
            "Shield",
            "Shield",
            "Shield",
            "Shield",
            "Shield",
            "Caldera",
            "Caldera",
            "Caldera",
            "Caldera",
            "Caldera",
            "Caldera",
            "Caldera",
            "Caldera",
            "Stratovolcano",
            "Stratovolcano",
        ],
    }
)

# Plot: reads only df and the constants above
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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)


def natural_earth(lon, lat):
    """Natural Earth projection (Savric et al. 2015): lon/lat in degrees -> planar x, y."""
    lam, phi = np.radians(lon), np.radians(lat)
    x = lam * (0.8707 - 0.131979 * phi**2 - 0.013791 * phi**4 + 0.003971 * phi**12 - 0.001529 * phi**13)
    y = phi * (1.007226 + 0.015085 * phi**2 - 0.044475 * phi**6 + 0.028874 * phi**9 - 0.005916 * phi**11)
    return x, y


df[MAP_X], df[MAP_Y] = natural_earth(df[LONGITUDE].to_numpy(), df[LATITUDE].to_numpy())

# Basemap: Natural Earth country polygons, Antarctica left out of the extent
with urllib.request.urlopen(BASEMAP_URL, timeout=60) as response:
    countries = json.load(response)["features"]
rings = []
for feature in countries:
    if feature["properties"]["NAME"] == "Antarctica":
        continue
    geometry = feature["geometry"]
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    for polygon in polygons:
        outline = np.asarray(polygon[0])
        rings.append(np.column_stack(natural_earth(outline[:, 0], outline[:, 1])))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.add_collection(PolyCollection(rings, facecolors=LAND, edgecolors=COAST, linewidths=0.4, zorder=1))

# Graticule: meridians and parallels in projected space, labelled on the axes in degrees
lat_line = np.linspace(-90, 90, 181)
lon_line = np.linspace(-180, 180, 361)
meridians = np.arange(-180, 181, GRATICULE_STEP)
parallels = np.arange(-60, 91, GRATICULE_STEP)
for lon in meridians:
    ax.plot(*natural_earth(np.full_like(lat_line, lon), lat_line), color=INK_SOFT, alpha=0.12, linewidth=0.5, zorder=0)
for lat in parallels:
    ax.plot(*natural_earth(lon_line, np.full_like(lon_line, lat)), color=INK_SOFT, alpha=0.12, linewidth=0.5, zorder=0)

sns.scatterplot(
    data=df,
    x=MAP_X,
    y=MAP_Y,
    hue=KIND,
    size=HEIGHT,
    sizes=(50, 420),
    palette=IMPRINT_PALETTE[: df[KIND].nunique()],
    alpha=0.8,
    edgecolor=PAGE_BG,
    linewidth=0.6,
    ax=ax,
    zorder=3,
)

# Extent and degree tick labels
x_min, y_min = natural_earth(-180, -60)[0], natural_earth(0, -60)[1]
x_max, y_max = natural_earth(180, 0)[0], natural_earth(0, 85)[1]
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)
ax.set_aspect("equal")
ax.set_xticks(
    natural_earth(meridians, np.zeros_like(meridians))[0],
    [f"{abs(m)}°{'W' if m < 0 else 'E' if m > 0 else ''}" for m in meridians],
)
ax.set_yticks(
    natural_earth(np.zeros_like(parallels), parallels)[1],
    [f"{abs(p)}°{'S' if p < 0 else 'N' if p > 0 else ''}" for p in parallels],
)
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")
ax.set_title("scatter-map-geographic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=8)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.xaxis.label.set_size(10)
ax.yaxis.label.set_size(10)

# Legend: seaborn's hue and size entries in one framed box over the empty south Pacific
legend = ax.legend(loc="lower left", fontsize=7, title_fontsize=8, framealpha=0.95, labelspacing=0.5, borderpad=0.8)
hue_colors = [to_rgb(c) for c in IMPRINT_PALETTE]
for handle in legend.legend_handles:
    if not any(np.allclose(to_rgb(handle.get_markerfacecolor()), c, atol=0.02) for c in hue_colors):
        handle.set_markerfacecolor(INK_SOFT)  # size entries: neutral swatches that show on both pages
sns.despine(ax=ax, left=True, bottom=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
