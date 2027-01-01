"""anyplot.ai
choropleth-basic: Choropleth Map with Regional Coloring
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import json
import os
import sys
import urllib.request


# Prevent matplotlib.py from shadowing the matplotlib package
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != script_dir]

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.path import Path  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
NO_DATA = "#D9D6CC" if THEME == "light" else "#3A3A35"

# Imprint palette and the sequential ramp for continuous values
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
GEOMETRY_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
)
GEOMETRY_KEY = "ADM0_A3"  # ISO alpha-3 code property in the Natural Earth file
GEOMETRY_ALIAS = {"SDS": "SSD", "KOS": "XKX"}  # Natural Earth codes that differ from the ISO / World Bank ones
CRIMEA_POINT = (34.3, 45.3)  # lon, lat inside Crimea, which the map draws as part of Ukraine
LAT_RANGE = (-58, 84)  # Antarctica is left out of the world view
# Robinson projection table: latitude (deg), parallel length, distance from equator
ROBINSON_LAT = np.arange(0, 95, 5)
ROBINSON_PLEN = np.array([
    1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216, 0.8962,
    0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322,
])  # fmt: skip
ROBINSON_PDFE = np.array([
    0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958, 0.5571,
    0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000,
])  # fmt: skip

# Columns: set these to your table's column names
COUNTRY = "Country (ISO alpha-3)"  # role: region_id
LIFE_EXPECTANCY = "Life expectancy at birth, 2023 (years)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("life_expectancy.csv")
# Source: World Bank, World Development Indicators, SP.DYN.LE00.IN (life expectancy at birth, 2023), CC BY 4.0
life_expectancy = {
    "AFG": 66.0, "AGO": 65.0, "ALB": 80.0, "ARE": 83.0, "ARG": 77.0, "ARM": 77.0, "AUS": 83.0, "AUT": 82.0,
    "AZE": 74.0, "BDI": 64.0, "BEL": 82.0, "BEN": 61.0, "BFA": 61.0, "BGD": 75.0, "BGR": 76.0, "BHS": 75.0,
    "BIH": 78.0, "BLR": 74.0, "BLZ": 74.0, "BOL": 69.0, "BRA": 76.0, "BRN": 75.0, "BTN": 73.0, "BWA": 69.0,
    "CAF": 57.0, "CAN": 82.0, "CHE": 84.0, "CHL": 81.0, "CHN": 78.0, "CIV": 62.0, "CMR": 64.0, "COD": 62.0,
    "COG": 66.0, "COL": 78.0, "CRI": 81.0, "CUB": 78.0, "CYP": 82.0, "CZE": 80.0, "DEU": 81.0, "DJI": 66.0,
    "DNK": 82.0, "DOM": 74.0, "DZA": 76.0, "ECU": 77.0, "EGY": 72.0, "ERI": 69.0, "ESP": 84.0, "EST": 79.0,
    "ETH": 67.0, "FIN": 82.0, "FJI": 67.0, "FRA": 83.0, "GAB": 68.0, "GBR": 81.0, "GEO": 74.0, "GHA": 65.0,
    "GIN": 61.0, "GMB": 66.0, "GNB": 64.0, "GNQ": 64.0, "GRC": 82.0, "GRL": 71.0, "GTM": 73.0, "GUY": 70.0,
    "HND": 73.0, "HRV": 78.0, "HTI": 65.0, "HUN": 77.0, "IDN": 71.0, "IND": 72.0, "IRL": 83.0, "IRN": 78.0,
    "IRQ": 72.0, "ISL": 82.0, "ISR": 83.0, "ITA": 83.0, "JAM": 71.0, "JOR": 78.0, "JPN": 84.0, "KAZ": 74.0,
    "KEN": 64.0, "KGZ": 72.0, "KHM": 71.0, "KOR": 83.0, "KWT": 83.0, "LAO": 69.0, "LBN": 78.0, "LBR": 62.0,
    "LBY": 69.0, "LKA": 77.0, "LSO": 57.0, "LTU": 77.0, "LUX": 83.0, "LVA": 75.0, "MAR": 75.0, "MDA": 71.0,
    "MDG": 64.0, "MEX": 75.0, "MKD": 75.0, "MLI": 60.0, "MMR": 67.0, "MNE": 78.0, "MNG": 72.0, "MOZ": 64.0,
    "MRT": 68.0, "MWI": 67.0, "MYS": 77.0, "NAM": 67.0, "NCL": 79.0, "NER": 61.0, "NGA": 54.0, "NIC": 75.0,
    "NLD": 82.0, "NOR": 83.0, "NPL": 70.0, "NZL": 82.0, "OMN": 80.0, "PAK": 68.0, "PAN": 80.0, "PER": 78.0,
    "PHL": 70.0, "PNG": 66.0, "POL": 78.0, "PRI": 82.0, "PRK": 74.0, "PRT": 82.0, "PRY": 74.0, "PSE": 65.0,
    "QAT": 82.0, "ROU": 76.0, "RUS": 73.0, "RWA": 68.0, "SAU": 79.0, "SDN": 66.0, "SEN": 69.0, "SLB": 71.0,
    "SLE": 62.0, "SLV": 72.0, "SOM": 59.0, "SRB": 76.0, "SSD": 58.0, "SUR": 74.0, "SVK": 78.0, "SVN": 82.0,
    "SWE": 83.0, "SWZ": 64.0, "SYR": 72.0, "TCD": 55.0, "TGO": 63.0, "THA": 76.0, "TJK": 72.0, "TKM": 70.0,
    "TLS": 68.0, "TTO": 73.0, "TUN": 77.0, "TUR": 77.0, "TZA": 67.0, "UGA": 68.0, "UKR": 73.0, "URY": 78.0,
    "USA": 78.0, "UZB": 72.0, "VEN": 73.0, "VNM": 75.0, "VUT": 71.0, "XKX": 78.0, "YEM": 69.0, "ZAF": 66.0,
    "ZMB": 66.0, "ZWE": 63.0,
}  # fmt: skip
df = pd.DataFrame({COUNTRY: list(life_expectancy), LIFE_EXPECTANCY: list(life_expectancy.values())})

# Plot: reads only df and the constants above
request = urllib.request.Request(GEOMETRY_URL, headers={"User-Agent": "anyplot.ai"})
with urllib.request.urlopen(request, timeout=30) as response:
    countries = json.load(response)["features"]

values = df.set_index(COUNTRY)[LIFE_EXPECTANCY].astype(float)
values = values[~values.index.duplicated()]

# Outer ring of every polygon, keyed by country code
shapes = []
for feature in countries:
    geometry = feature["geometry"]
    polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    code = feature["properties"][GEOMETRY_KEY]
    shapes.extend([code, np.asarray(polygon[0], dtype=float)] for polygon in polygons)

# Crimea is drawn as part of Ukraine (UN General Assembly view): the Russian polygon that contains
# CRIMEA_POINT joins Ukraine's ring along their shared border vertices, so no border runs between them
crimea = next(s for s in shapes if s[0] == "RUS" and Path(s[1]).contains_point(CRIMEA_POINT))
peninsula = crimea[1][:-1]
ukraine = next(s for s in shapes if s[0] == "UKR" and (s[1][:, None] == peninsula[None]).all(-1).any())
outline = ukraine[1]
shared = np.flatnonzero((outline[:, None] == peninsula[None]).all(-1).any(1))  # Ukraine ring, along the border
coast_idx = np.flatnonzero(~(peninsula[:, None] == outline[None]).all(-1).any(1))  # Crimea ring, off the border
coast = peninsula[coast_idx]
if not np.array_equal(peninsula[coast_idx[0] - 1], outline[shared[0]]):
    coast = coast[::-1]  # walk the coast from Ukraine's first border vertex to its last
ukraine[1] = np.vstack([outline[: shared[0] + 1], coast, outline[shared[-1] :]])
shapes = [s for s in shapes if s is not crimea]

# Project every ring to Robinson; regions missing from df keep NaN and render as no-data
rings, ring_values = [], []
for code, ring in shapes:
    lon, lat = ring.T
    if lat.max() < LAT_RANGE[0]:
        continue
    lat = np.clip(lat, -90, 90)
    x = 0.8487 * np.interp(np.abs(lat), ROBINSON_LAT, ROBINSON_PLEN) * np.radians(lon)
    y = 1.3523 * np.sign(lat) * np.interp(np.abs(lat), ROBINSON_LAT, ROBINSON_PDFE)
    rings.append(np.column_stack([x, y]))
    ring_values.append(values.get(GEOMETRY_ALIAS.get(code, code), np.nan))

# Map outline: the Robinson frame from the west edge to the east edge
frame_lat = np.linspace(LAT_RANGE[0], LAT_RANGE[1], 120)
frame_x = 0.8487 * np.interp(np.abs(frame_lat), ROBINSON_LAT, ROBINSON_PLEN) * np.pi
frame_y = 1.3523 * np.sign(frame_lat) * np.interp(np.abs(frame_lat), ROBINSON_LAT, ROBINSON_PDFE)
frame = np.column_stack([np.r_[frame_x, -frame_x[::-1]], np.r_[frame_y, frame_y[::-1]]])

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.0, 0.08, 0.9, 0.78])
ax.set_facecolor(PAGE_BG)

ax.fill(frame[:, 0], frame[:, 1], color=ELEVATED_BG, edgecolor=INK_SOFT, linewidth=0.6, zorder=0)

regions = PolyCollection(
    rings,
    array=np.ma.masked_invalid(ring_values),
    cmap=imprint_seq.with_extremes(bad=NO_DATA),
    norm=plt.Normalize(np.nanmin(ring_values), np.nanmax(ring_values)),
    edgecolors=PAGE_BG,
    linewidths=0.25,
    zorder=1,
)
ax.add_collection(regions)

ax.set_xlim(frame[:, 0].min() * 1.01, frame[:, 0].max() * 1.01)
ax.set_ylim(frame[:, 1].min() * 1.02, frame[:, 1].max() * 1.02)
ax.set_aspect("equal")
ax.set_axis_off()

# Color legend for the value range, plus a swatch for regions without data
cax = fig.add_axes([0.918, 0.2, 0.016, 0.57])
cbar = fig.colorbar(regions, cax=cax)
cbar.set_label(LIFE_EXPECTANCY, fontsize=9, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, length=2)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

legend = ax.legend(
    handles=[Patch(facecolor=NO_DATA, edgecolor=INK_SOFT, linewidth=0.4, label="No data")],
    loc="lower left",
    bbox_to_anchor=(0.02, 0.02),
    fontsize=8,
    frameon=False,
)
plt.setp(legend.get_texts(), color=INK_SOFT)

# Title
title = "World Life Expectancy · choropleth-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, x=0.45, y=0.9, fontsize=title_fontsize, color=INK)

plt.savefig(os.path.join(script_dir, f"plot-{THEME}.png"), dpi=400, facecolor=PAGE_BG)
