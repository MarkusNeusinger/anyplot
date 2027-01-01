"""anyplot.ai
heatmap-geographic: Geographic Heatmap for Spatial Density
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import patheffects
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.path import Path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields; its opacity rises from zero with the density,
# so the basemap shows through and the layer fades out without a hard edge
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list(
    "imprint_seq", [(pos, (*to_rgb(hex_color), pos**0.7)) for pos, hex_color in SEQ_FIELDS]
)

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

# Constants: basemap geometry of the Tokyo Bay shoreline and JR rail lines as (longitude, latitude), simplified
BAY_SHORE = [
    (139.700, 35.480),
    (139.740, 35.580),
    (139.752, 35.625),
    (139.770, 35.633),
    (139.785, 35.645),
    (139.800, 35.652),
    (139.900, 35.640),
]
RAIL_LINES = [
    # JR Yamanote west side: Shibuya, Harajuku, Yoyogi, Shinjuku, Shin-Okubo, Takadanobaba
    [(139.702, 35.658), (139.703, 35.670), (139.702, 35.683), (139.700, 35.690), (139.700, 35.701), (139.704, 35.713)],
    # JR Chuo line: Shinjuku, Yotsuya, Ochanomizu, Kanda, Tokyo
    [(139.700, 35.690), (139.730, 35.686), (139.765, 35.700), (139.771, 35.692), (139.767, 35.681)],
    # JR Yamanote east side: Ueno, Akihabara, Kanda, Tokyo, Yurakucho, Shimbashi
    [(139.777, 35.713), (139.774, 35.698), (139.771, 35.692), (139.767, 35.681), (139.763, 35.675), (139.758, 35.666)],
]
BAY_FLOOR = 35.480  # southern edge of the water polygon
BAY_EAST = 139.950  # eastern edge of the water polygon
OUTSIDE = "Scattered"  # group name for check-ins that belong to no district

# Columns: set these to your table's column names
LATITUDE = "Latitude (°N)"  # role: latitude
LONGITUDE = "Longitude (°E)"  # role: longitude
DISTRICT = "District"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("checkins.csv")
rng = np.random.default_rng(42)
water = Path([*BAY_SHORE, (BAY_EAST, BAY_SHORE[-1][1]), (BAY_EAST, BAY_FLOOR), BAY_SHORE[0]])
districts = {
    # name: (centre latitude, centre longitude, spread in degrees, check-ins)
    "Shinjuku": (35.690, 139.700, 0.012, 280),
    "Shibuya": (35.660, 139.699, 0.010, 220),
    "Ginza": (35.672, 139.763, 0.008, 180),
    "Akihabara": (35.700, 139.773, 0.007, 140),
}
groups = {**districts, OUTSIDE: (None, None, None, 180)}
frames = []
for name, (lat, lon, spread, count) in groups.items():
    # draw extra candidates and keep the first `count` that lie on land
    if name == OUTSIDE:
        lats, lons = rng.uniform(35.63, 35.73, count * 3), rng.uniform(139.67, 139.80, count * 3)
    else:
        lats, lons = rng.normal(lat, spread, count * 3), rng.normal(lon, spread, count * 3)
    on_land = ~water.contains_points(np.column_stack([lons, lats]))
    frames.append(pd.DataFrame({LATITUDE: lats[on_land][:count], LONGITUDE: lons[on_land][:count], DISTRICT: name}))
df = pd.concat(frames, ignore_index=True)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Basemap: bay water and shoreline
shore_lon, shore_lat = zip(*BAY_SHORE, strict=True)
water_lon = [*shore_lon, BAY_EAST, BAY_EAST, shore_lon[0]]
water_lat = [*shore_lat, shore_lat[-1], BAY_FLOOR, BAY_FLOOR]
ax.fill(water_lon, water_lat, color=IMPRINT_PALETTE[5], alpha=0.16, linewidth=0, zorder=0)
ax.plot(shore_lon, shore_lat, color=INK_SOFT, linewidth=1.4, zorder=1)
# Basemap: rail lines that run through the hot spots
for line in RAIL_LINES:
    rail_lon, rail_lat = zip(*line, strict=True)
    ax.plot(rail_lon, rail_lat, color=INK_SOFT, linewidth=1.0, linestyle=(0, (5, 2)), alpha=0.8, zorder=1)

# KDE geographic heatmap, translucent so the shoreline shows through
sns.kdeplot(
    data=df, x=LONGITUDE, y=LATITUDE, ax=ax, fill=True, cmap=imprint_seq, levels=30, thresh=0.12, zorder=2, cbar=False
)

# Scatter overlay: individual check-in locations
ax.scatter(df[LONGITUDE], df[LATITUDE], s=5, alpha=0.35, color=INK_MUTED, edgecolors="none", zorder=5)

# District labels at the centre of each group, placed just above it
centres = df[df[DISTRICT] != OUTSIDE].groupby(DISTRICT, sort=False)[[LONGITUDE, LATITUDE]].median()
for name, row in centres.iterrows():
    ax.annotate(
        name,
        (row[LONGITUDE], row[LATITUDE]),
        xytext=(0, 14),
        textcoords="offset points",
        fontsize=8,
        color=INK,
        ha="center",
        va="center",
        fontweight="semibold",
        zorder=6,
        path_effects=[patheffects.withStroke(linewidth=2.5, foreground=PAGE_BG)],
    )

# Bay label near the water, offset from the shoreline's east end
ax.annotate(
    "Tokyo Bay",
    (shore_lon[-2], shore_lat[-2]),
    xytext=(40, -26),
    textcoords="offset points",
    fontsize=9,
    color=INK_SOFT,
    style="italic",
    ha="center",
    zorder=6,
)

# Style
ax.set_xlabel(LONGITUDE, fontsize=10)
ax.set_ylabel(LATITUDE, fontsize=10)
ax.set_title(
    "Tokyo Check-ins · heatmap-geographic · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    color=INK,
    pad=8,
)
ax.tick_params(axis="both", labelsize=8)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.2f}°"))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.2f}°"))

# View: data extent with a margin, equal ground distance via the latitude correction
pad_lon = 0.12 * np.ptp(df[LONGITUDE])
pad_lat = 0.12 * np.ptp(df[LATITUDE])
ax.set_xlim(df[LONGITUDE].min() - pad_lon, df[LONGITUDE].max() + pad_lon)
ax.set_ylim(df[LATITUDE].min() - pad_lat, df[LATITUDE].max() + pad_lat)
ax.set_aspect(1 / np.cos(np.radians(df[LATITUDE].mean())), adjustable="datalim")

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(True, alpha=0.10, linewidth=0.6)

# Colorbar over the full 0-250 scale, with the layer's own norm and ramp
density_layer = next(c for c in ax.collections if hasattr(c, "levels"))
density_layer.set_clim(density_layer.get_clim()[0], 250)
cbar = fig.colorbar(plt.cm.ScalarMappable(norm=density_layer.norm, cmap=imprint_seq), ax=ax, shrink=0.8)
cbar.set_label("Check-in density")
cbar_ax = cbar.ax
cbar_ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar_ax.yaxis.label.set_color(INK)
cbar_ax.yaxis.label.set_fontsize(10)
cbar_ax.set_yticks([50, 100, 150, 200, 250])

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
