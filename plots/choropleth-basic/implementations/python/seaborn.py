""" anyplot.ai
choropleth-basic: Choropleth Map with Regional Coloring
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-31
"""

import json
import os
from urllib.request import urlopen

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, LogNorm, to_rgb
from matplotlib.path import Path
from matplotlib.ticker import FuncFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored regions fill the plot), stops per theme
if THEME == "light":
    SEQ_FIELDS = [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
else:
    SEQ_FIELDS = [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
INK_DARK, INK_LIGHT = "#1A1A17", "#F0EFE8"  # the two inks; each state code takes the one that contrasts more

sns.set_theme(
    style="white",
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

# Constants: US state outlines and an Albers Equal Area composite (Alaska and Hawaii
# get their own Albers parameters and are moved next to the lower 48)
GEOJSON_URL = "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"
ALBERS_LOWER48 = {"lon0": -96.0, "lat0": 37.5, "p1": 29.5, "p2": 45.5, "scale": 1.0, "shift": (0.0, 0.0)}
ALBERS_PLACED = {
    "Alaska": {"lon0": -154.0, "lat0": 50.0, "p1": 55.0, "p2": 65.0, "scale": 0.35, "shift": (-0.27, -0.29)},
    "Hawaii": {"lon0": -157.0, "lat0": 3.0, "p1": 8.0, "p2": 18.0, "scale": 1.0, "shift": (-0.12, -0.54)},
}
CELL = 0.0012  # side of one heatmap cell in projected units
LABEL_MIN_AREA = 0.0017  # smallest projected area that holds a state code

# Columns: set these to your table's column names
STATE = "State"  # role: region_id
STATE_CODE = "State code"  # role: extra
DENSITY = "People per square mile, 2020"  # role: value

# Data: 2020 US Census population density of the 50 states and DC;
# replace this block with your own table,
# for example df = pd.read_csv("states.csv")
states = [
    ("Alabama", "AL", 99.2),
    ("Alaska", "AK", 1.3),
    ("Arizona", "AZ", 62.9),
    ("Arkansas", "AR", 57.9),
    ("California", "CA", 253.7),
    ("Colorado", "CO", 55.7),
    ("Connecticut", "CT", 744.7),
    ("Delaware", "DE", 508.0),
    ("District of Columbia", "DC", 11280.0),
    ("Florida", "FL", 401.4),
    ("Georgia", "GA", 185.6),
    ("Hawaii", "HI", 226.6),
    ("Idaho", "ID", 22.3),
    ("Illinois", "IL", 230.8),
    ("Indiana", "IN", 189.4),
    ("Iowa", "IA", 57.1),
    ("Kansas", "KS", 35.9),
    ("Kentucky", "KY", 114.1),
    ("Louisiana", "LA", 107.8),
    ("Maine", "ME", 44.2),
    ("Maryland", "MD", 636.1),
    ("Massachusetts", "MA", 901.2),
    ("Michigan", "MI", 178.0),
    ("Minnesota", "MN", 71.7),
    ("Mississippi", "MS", 63.1),
    ("Missouri", "MO", 89.5),
    ("Montana", "MT", 7.4),
    ("Nebraska", "NE", 25.5),
    ("Nevada", "NV", 28.3),
    ("New Hampshire", "NH", 153.8),
    ("New Jersey", "NJ", 1263.0),
    ("New Mexico", "NM", 17.5),
    ("New York", "NY", 428.7),
    ("North Carolina", "NC", 214.7),
    ("North Dakota", "ND", 11.3),
    ("Ohio", "OH", 288.8),
    ("Oklahoma", "OK", 57.7),
    ("Oregon", "OR", 44.1),
    ("Pennsylvania", "PA", 290.6),
    ("Rhode Island", "RI", 1061.4),
    ("South Carolina", "SC", 170.2),
    ("South Dakota", "SD", 11.7),
    ("Tennessee", "TN", 167.6),
    ("Texas", "TX", 111.6),
    ("Utah", "UT", 39.7),
    ("Vermont", "VT", 69.8),
    ("Virginia", "VA", 218.6),
    ("Washington", "WA", 115.9),
    ("West Virginia", "WV", 74.6),
    ("Wisconsin", "WI", 108.8),
    ("Wyoming", "WY", 5.9),
]
df = pd.DataFrame(states, columns=[STATE, STATE_CODE, DENSITY])

# Plot: reads only df and the constants above
with urlopen(GEOJSON_URL, timeout=30) as response:
    features = json.load(response)["features"]


def luminance(color):
    """WCAG relative luminance of a matplotlib color."""
    rgb = np.array(to_rgb(color))
    return np.array([0.2126, 0.7152, 0.0722]) @ np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def albers(lon, lat, lon0, lat0, p1, p2, scale, shift):
    """Albers Equal Area conic on the unit sphere, then scaled and moved into place."""
    lon, lat = np.radians(lon), np.radians(lat)
    lon0, lat0, p1, p2 = np.radians([lon0, lat0, p1, p2])
    n = (np.sin(p1) + np.sin(p2)) / 2
    c = np.cos(p1) ** 2 + 2 * n * np.sin(p1)
    rho0 = np.sqrt(c - 2 * n * np.sin(lat0)) / n
    rho = np.sqrt(c - 2 * n * np.sin(lat)) / n
    theta = n * (lon - lon0)
    return np.column_stack([rho * np.sin(theta) * scale + shift[0], (rho0 - rho * np.cos(theta)) * scale + shift[1]])


values = pd.to_numeric(df[DENSITY], errors="coerce")
lookup = dict(zip(df[STATE], values, strict=True))
codes = dict(zip(df[STATE], df[STATE_CODE], strict=True))

# The color scale ends in an open step: DC (far above every state) takes the top color
# and the states fill the whole ramp; the top is the second-highest value rounded up to 100
VMIN = 10 ** np.floor(np.log10(values.min()))
VMAX = np.ceil(np.sort(values.to_numpy())[-2] / 100) * 100
norm = LogNorm(vmin=VMIN, vmax=VMAX)

shaded, shaded_values, labels = [], [], []
for feature in features:
    name = feature["properties"]["name"]
    if name not in lookup:  # the map shows the 50 states and the District
        continue
    params = ALBERS_PLACED.get(name, ALBERS_LOWER48)
    geometry = feature["geometry"]
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    rings = []
    for polygon in polygons:
        ring = np.asarray(polygon[0], dtype=float)
        lon = np.where(ring[:, 0] > 0, ring[:, 0] - 360, ring[:, 0])  # Aleutians past the antimeridian
        rings.append(albers(lon, ring[:, 1], **params))
    value = lookup[name]
    shaded.extend(rings)
    shaded_values.extend([value] * len(rings))
    # State code at the interior point farthest from the outline of the largest part,
    # where the part is big enough to hold it
    areas = [abs(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) / 2 for x, y in (ring.T for ring in rings)]
    ring = rings[int(np.argmax(areas))]
    if name in codes and max(areas) >= LABEL_MIN_AREA:
        gx, gy = np.meshgrid(*(np.linspace(ring[:, i].min(), ring[:, i].max(), 40) for i in range(2)))
        candidates = np.column_stack([gx.ravel(), gy.ravel()])
        candidates = candidates[Path(ring).contains_points(candidates)]
        start, edge = ring[:-1], np.diff(ring, axis=0)
        offset = candidates[:, None, :] - start[None, :, :]
        t = np.clip((offset * edge).sum(-1) / np.maximum((edge**2).sum(-1), 1e-12), 0, 1)
        clearance = np.linalg.norm(offset - t[..., None] * edge, axis=-1).min(axis=1)
        cx, cy = candidates[np.argmax(clearance)]
        # Ink with the higher WCAG contrast against this state's fill
        lum = luminance(imprint_seq(norm(value)))
        contrast = [(max(lum, k) + 0.05) / (min(lum, k) + 0.05) for k in (luminance(INK_DARK), luminance(INK_LIGHT))]
        labels.append((cx, cy, codes[name], (INK_DARK, INK_LIGHT)[int(np.argmax(contrast))]))

# Rasterize the states onto a fine grid of square cells so seaborn's heatmap draws the map;
# rows run from north to south, as in the heatmap
all_points = np.vstack(shaded)
x0, y1 = all_points[:, 0].min(), all_points[:, 1].max()
cols = int(np.ceil((all_points[:, 0].max() - x0) / CELL))
rows = int(np.ceil((y1 - all_points[:, 1].min()) / CELL))
grid = np.full((rows, cols), np.nan)
for ring, value in zip(shaded, shaded_values, strict=True):
    c_lo, c_hi = (
        np.floor((ring[:, 0].min() - x0) / CELL).astype(int),
        np.ceil((ring[:, 0].max() - x0) / CELL).astype(int),
    )
    r_lo, r_hi = (
        np.floor((y1 - ring[:, 1].max()) / CELL).astype(int),
        np.ceil((y1 - ring[:, 1].min()) / CELL).astype(int),
    )
    c_idx, r_idx = np.meshgrid(np.arange(c_lo, min(c_hi, cols)), np.arange(r_lo, min(r_hi, rows)))
    centers = np.column_stack([x0 + (c_idx.ravel() + 0.5) * CELL, y1 - (r_idx.ravel() + 0.5) * CELL])
    inside = Path(ring).contains_points(centers)
    grid[r_idx.ravel()[inside], c_idx.ravel()[inside]] = value


def to_cells(points):
    """Projected coordinates to heatmap cell coordinates."""
    return np.column_stack([(points[:, 0] - x0) / CELL, (y1 - points[:, 1]) / CELL])


fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.heatmap(
    grid,
    cmap=imprint_seq,
    norm=norm,
    xticklabels=False,
    yticklabels=False,
    ax=ax,
    cbar_kws={"shrink": 0.72, "aspect": 22, "pad": 0.01, "extend": "max"},
)
cbar = ax.collections[0].colorbar

# State boundaries as quiet page-colored gaps between the filled regions
ax.add_collection(
    PolyCollection([to_cells(ring) for ring in shaded], facecolors="none", edgecolors=PAGE_BG, linewidths=0.4)
)

labels = [(*to_cells(np.array([[cx, cy]]))[0], code, ink) for cx, cy, code, ink in labels]
for cx, cy, code, code_ink in labels:
    ax.text(cx, cy, code, ha="center", va="center", fontsize=6.5, fontweight="bold", color=code_ink)

# Colorbar
cbar.set_ticks([10**k for k in range(int(np.log10(VMIN)), int(np.log10(VMAX)) + 1)])
cbar.set_label(DENSITY, fontsize=9, color=INK, labelpad=6)
cbar.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, length=0, which="both")
cbar.outline.set_visible(False)

# Style
title = "choropleth-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=round(12 * min(1.0, 67 / len(title))), fontweight="medium", color=INK, pad=6)
ax.set_aspect("equal")
ax.set_axis_off()

fig.subplots_adjust(left=0.01, right=0.99, top=0.94, bottom=0.02)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
