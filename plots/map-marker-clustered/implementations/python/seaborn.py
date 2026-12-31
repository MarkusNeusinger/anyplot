""" anyplot.ai
map-marker-clustered: Clustered Marker Map
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-31
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from sklearn.cluster import AgglomerativeClustering


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, 4 categories
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#AE3030", "#4467A3", "#BD8233", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LAT = "Latitude (°)"  # role: lat
LON = "Longitude (°)"  # role: lon
CATEGORY = "Business Type"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("stores.csv")
np.random.seed(42)
n_points = 500
category_names = ["Coffee Shop", "Restaurant", "Bookstore", "Gym"]

# Business hubs on land: Manhattan, Brooklyn, Queens, Bronx, Newark, Jersey City, White Plains, Nassau
neighborhood_centers = np.array(
    [
        [40.75, -73.99],
        [40.66, -73.95],
        [40.73, -73.82],
        [40.85, -73.88],
        [40.73, -74.17],
        [40.72, -74.07],
        [41.03, -73.77],
        [40.72, -73.60],
    ]
)
points_per_neighborhood = n_points // len(neighborhood_centers)

lats, lons, categories = [], [], []
for i, center in enumerate(neighborhood_centers):
    n_pts = points_per_neighborhood + (n_points % len(neighborhood_centers) if i == 0 else 0)
    lats.extend(np.random.normal(center[0], 0.03, n_pts))
    lons.extend(np.random.normal(center[1], 0.03, n_pts))
    categories.extend(np.random.choice(category_names, n_pts))

df = pd.DataFrame({LAT: lats, LON: lons, CATEGORY: categories})

# Plot
category_palette = dict(zip(category_names, IMPRINT_PALETTE, strict=False))

# Land outlines (lon, lat) of New York, New Jersey, Connecticut and Pennsylvania from the U.S. Census Bureau
# cartographic boundary file cb_2023_us_state_500k (public domain), clipped to the map and simplified.
# Water is the page color: the Hudson, the Upper Bay, the East River and Long Island Sound stay open.
LAND_OUTLINES = [
    [
        (-73.2, 41.158),
        (-73.216, 41.148),
        (-73.22, 41.153),
        (-73.228, 41.143),
        (-73.235, 41.144),
        (-73.243, 41.128),
        (-73.262, 41.118),
        (-73.287, 41.128),
        (-73.299, 41.125),
        (-73.299, 41.12),
        (-73.309, 41.115),
        (-73.336, 41.112),
        (-73.35, 41.106),
        (-73.353, 41.102),
        (-73.368, 41.107),
        (-73.365, 41.097),
        (-73.383, 41.095),
        (-73.38, 41.09),
        (-73.388, 41.091),
        (-73.393, 41.082),
        (-73.402, 41.086),
        (-73.408, 41.081),
        (-73.408, 41.071),
        (-73.433, 41.056),
        (-73.451, 41.058),
        (-73.46, 41.053),
        (-73.458, 41.059),
        (-73.467, 41.061),
        (-73.472, 41.055),
        (-73.467, 41.052),
        (-73.474, 41.051),
        (-73.47, 41.047),
        (-73.476, 41.044),
        (-73.477, 41.036),
        (-73.483, 41.046),
        (-73.489, 41.041),
        (-73.494, 41.048),
        (-73.501, 41.047),
        (-73.508, 41.039),
        (-73.523, 41.037),
        (-73.517, 41.03),
        (-73.523, 41.02),
        (-73.53, 41.017),
        (-73.53, 41.029),
        (-73.535, 41.032),
        (-73.562, 41.017),
        (-73.57, 41.002),
        (-73.584, 41.001),
        (-73.596, 41.016),
        (-73.625, 41.006),
        (-73.627, 41.002),
        (-73.64, 41.003),
        (-73.657, 40.988),
        (-73.662, 40.989),
        (-73.665, 40.984),
        (-73.656, 40.98),
        (-73.66, 40.969),
        (-73.678, 40.964),
        (-73.686, 40.945),
        (-73.698, 40.941),
        (-73.693, 40.955),
        (-73.705, 40.94),
        (-73.709, 40.941),
        (-73.709, 40.945),
        (-73.716, 40.945),
        (-73.721, 40.941),
        (-73.722, 40.932),
        (-73.734, 40.922),
        (-73.737, 40.928),
        (-73.742, 40.928),
        (-73.744, 40.918),
        (-73.757, 40.913),
        (-73.767, 40.897),
        (-73.783, 40.882),
        (-73.793, 40.884),
        (-73.795, 40.879),
        (-73.786, 40.879),
        (-73.783, 40.871),
        (-73.791, 40.869),
        (-73.8, 40.849),
        (-73.805, 40.855),
        (-73.804, 40.862),
        (-73.818, 40.864),
        (-73.813, 40.859),
        (-73.813, 40.854),
        (-73.817, 40.853),
        (-73.814, 40.826),
        (-73.807, 40.825),
        (-73.805, 40.819),
        (-73.798, 40.817),
        (-73.803, 40.811),
        (-73.79, 40.805),
        (-73.794, 40.804),
        (-73.794, 40.789),
        (-73.776, 40.796),
        (-73.771, 40.788),
        (-73.774, 40.786),
        (-73.756, 40.766),
        (-73.75, 40.785),
        (-73.753, 40.8),
        (-73.766, 40.811),
        (-73.754, 40.821),
        (-73.757, 40.834),
        (-73.753, 40.838),
        (-73.739, 40.828),
        (-73.722, 40.822),
        (-73.713, 40.803),
        (-73.704, 40.817),
        (-73.706, 40.823),
        (-73.7, 40.835),
        (-73.708, 40.834),
        (-73.713, 40.839),
        (-73.725, 40.839),
        (-73.728, 40.833),
        (-73.73, 40.842),
        (-73.738, 40.848),
        (-73.728, 40.853),
        (-73.731, 40.865),
        (-73.714, 40.87),
        (-73.677, 40.857),
        (-73.66, 40.835),
        (-73.649, 40.829),
        (-73.653, 40.836),
        (-73.652, 40.85),
        (-73.648, 40.854),
        (-73.656, 40.865),
        (-73.654, 40.878),
        (-73.633, 40.903),
        (-73.618, 40.898),
        (-73.57, 40.915),
        (-73.548, 40.909),
        (-73.521, 40.918),
        (-73.521, 40.915),
        (-73.507, 40.909),
        (-73.508, 40.901),
        (-73.517, 40.901),
        (-73.52, 40.887),
        (-73.533, 40.885),
        (-73.534, 40.89),
        (-73.524, 40.898),
        (-73.524, 40.91),
        (-73.548, 40.904),
        (-73.548, 40.886),
        (-73.542, 40.877),
        (-73.528, 40.878),
        (-73.506, 40.872),
        (-73.511, 40.888),
        (-73.509, 40.894),
        (-73.495, 40.895),
        (-73.488, 40.877),
        (-73.469, 40.866),
        (-73.465, 40.868),
        (-73.471, 40.875),
        (-73.475, 40.898),
        (-73.49, 40.92),
        (-73.497, 40.923),
        (-73.493, 40.941),
        (-73.485, 40.946),
        (-73.464, 40.938),
        (-73.438, 40.935),
        (-73.43, 40.929),
        (-73.429, 40.921),
        (-73.436, 40.911),
        (-73.434, 40.909),
        (-73.413, 40.904),
        (-73.397, 40.909),
        (-73.38, 40.9),
        (-73.374, 40.913),
        (-73.362, 40.904),
        (-73.358, 40.893),
        (-73.352, 40.898),
        (-73.358, 40.911),
        (-73.354, 40.913),
        (-73.352, 40.923),
        (-73.37, 40.93),
        (-73.39, 40.924),
        (-73.404, 40.931),
        (-73.402, 40.954),
        (-73.393, 40.955),
        (-73.366, 40.932),
        (-73.345, 40.924),
        (-73.331, 40.93),
        (-73.295, 40.924),
        (-73.228, 40.906),
        (-73.2, 40.914),
        (-73.2, 40.633),
        (-73.262, 40.622),
        (-73.306, 40.621),
        (-73.326, 40.633),
        (-73.342, 40.633),
        (-73.417, 40.611),
        (-73.572, 40.578),
        (-73.571, 40.584),
        (-73.578, 40.586),
        (-73.611, 40.588),
        (-73.641, 40.583),
        (-73.754, 40.585),
        (-73.752, 40.592),
        (-73.775, 40.591),
        (-73.834, 40.577),
        (-73.938, 40.544),
        (-73.94, 40.554),
        (-73.935, 40.557),
        (-73.882, 40.568),
        (-73.879, 40.575),
        (-73.883, 40.579),
        (-73.896, 40.578),
        (-73.9, 40.588),
        (-73.916, 40.582),
        (-73.93, 40.584),
        (-73.933, 40.582),
        (-73.932, 40.576),
        (-74.002, 40.571),
        (-74.013, 40.578),
        (-73.998, 40.582),
        (-73.997, 40.591),
        (-74.011, 40.601),
        (-74.031, 40.605),
        (-74.04, 40.615),
        (-74.042, 40.626),
        (-74.033, 40.644),
        (-74.028, 40.645),
        (-74.008, 40.662),
        (-74.0, 40.664),
        (-74.01, 40.669),
        (-74.012, 40.665),
        (-74.018, 40.666),
        (-74.019, 40.68),
        (-74.008, 40.686),
        (-73.997, 40.706),
        (-74.016, 40.702),
        (-74.019, 40.707),
        (-74.017, 40.717),
        (-74.029, 40.719),
        (-74.035, 40.706),
        (-74.039, 40.706),
        (-74.055, 40.691),
        (-74.065, 40.696),
        (-74.07, 40.691),
        (-74.07, 40.684),
        (-74.078, 40.675),
        (-74.064, 40.669),
        (-74.07, 40.661),
        (-74.087, 40.667),
        (-74.091, 40.664),
        (-74.087, 40.654),
        (-74.095, 40.649),
        (-74.144, 40.644),
        (-74.144, 40.651),
        (-74.102, 40.702),
        (-74.106, 40.705),
        (-74.108, 40.716),
        (-74.121, 40.717),
        (-74.123, 40.712),
        (-74.121, 40.704),
        (-74.13, 40.69),
        (-74.144, 40.68),
        (-74.139, 40.674),
        (-74.149, 40.66),
        (-74.157, 40.663),
        (-74.203, 40.634),
        (-74.206, 40.626),
        (-74.206, 40.606),
        (-74.201, 40.602),
        (-74.202, 40.597),
        (-74.207, 40.593),
        (-74.214, 40.565),
        (-74.22, 40.559),
        (-74.232, 40.562),
        (-74.252, 40.553),
        (-74.255, 40.549),
        (-74.249, 40.523),
        (-74.273, 40.488),
        (-74.266, 40.471),
        (-74.262, 40.465),
        (-74.21, 40.447),
        (-74.206, 40.439),
        (-74.194, 40.441),
        (-74.181, 40.457),
        (-74.158, 40.447),
        (-74.135, 40.455),
        (-74.111, 40.443),
        (-74.088, 40.438),
        (-74.059, 40.423),
        (-74.006, 40.411),
        (-74.001, 40.412),
        (-73.995, 40.419),
        (-73.992, 40.443),
        (-74.002, 40.449),
        (-74.006, 40.465),
        (-74.019, 40.475),
        (-74.011, 40.478),
        (-74.003, 40.476),
        (-73.986, 40.454),
        (-73.982, 40.42),
        (-73.976, 40.4),
        (-74.5, 40.4),
        (-74.5, 41.25),
        (-73.2, 41.25),
        (-73.2, 41.158),
    ],
    [
        (-74.256, 40.508),
        (-74.241, 40.519),
        (-74.242, 40.531),
        (-74.248, 40.543),
        (-74.228, 40.555),
        (-74.212, 40.557),
        (-74.204, 40.589),
        (-74.195, 40.602),
        (-74.196, 40.616),
        (-74.202, 40.62),
        (-74.201, 40.631),
        (-74.188, 40.643),
        (-74.174, 40.645),
        (-74.154, 40.637),
        (-74.086, 40.649),
        (-74.071, 40.643),
        (-74.072, 40.624),
        (-74.053, 40.604),
        (-74.054, 40.599),
        (-74.135, 40.53),
        (-74.14, 40.533),
        (-74.128, 40.541),
        (-74.132, 40.546),
        (-74.138, 40.545),
        (-74.142, 40.537),
        (-74.157, 40.529),
        (-74.184, 40.519),
        (-74.195, 40.51),
        (-74.209, 40.511),
        (-74.22, 40.503),
        (-74.25, 40.497),
        (-74.256, 40.508),
    ],
]

# Marker area in pt² grows linearly with the cluster count, up to a reference count
SIZE_RANGE = (90, 420)
SIZE_COUNT_RANGE = (1, n_points / 8)
GAP_PT = 4.5

# Set seaborn theme with theme-adaptive chrome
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

# Plot
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Basemap — Census land outlines, quieter than the markers
land_fill = "#ECE8D9" if THEME == "light" else "#24241F"
land_edge = "#B9B5A5" if THEME == "light" else "#4A4A44"
for outline in LAND_OUTLINES:
    ax.add_patch(mpatches.Polygon(outline, facecolor=land_fill, edgecolor=land_edge, linewidth=0.8, zorder=0))

# Style
ax.set_xlabel("Longitude (°)", fontsize=10, color=INK)
ax.set_ylabel("Latitude (°)", fontsize=10, color=INK)
ax.set_title("map-marker-clustered · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.set_aspect(1 / np.cos(np.radians(40.8)))
ax.set_xlim(-74.35, -73.4)
ax.set_ylim(40.48, 41.15)
sns.despine(ax=ax, left=False, bottom=False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.grid(True, alpha=0.10, linestyle="-", linewidth=0.6, color=INK)

# Fix the layout first, so that marker sizes in points can be compared with map distances
plt.tight_layout()
fig.canvas.draw()


def marker_area(count):
    """Marker area in pt² for a cluster of `count` points."""
    share = np.clip((count - SIZE_COUNT_RANGE[0]) / (SIZE_COUNT_RANGE[1] - SIZE_COUNT_RANGE[0]), 0, 1)
    return SIZE_RANGE[0] + share * (SIZE_RANGE[1] - SIZE_RANGE[0])


# Apply hierarchical clustering to group nearby markers
coords = df[[LAT, LON]].values
clustering = AgglomerativeClustering(n_clusters=None, distance_threshold=0.1, linkage="ward")
df["cluster"] = clustering.fit_predict(coords)

# Merge neighboring clusters until no two marker circles touch (distances and radii in points)
while True:
    cluster_stats = (
        df.groupby("cluster")
        .agg(
            lat_center=(LAT, "mean"),
            lon_center=(LON, "mean"),
            count=(LAT, "size"),
            dominant_category=(CATEGORY, lambda x: x.mode().iloc[0]),
        )
        .reset_index()
    )
    centers_pt = ax.transData.transform(cluster_stats[["lon_center", "lat_center"]].values) * 72 / fig.dpi
    radii_pt = np.sqrt(marker_area(cluster_stats["count"].values)) / 2 + GAP_PT
    gaps = np.linalg.norm(centers_pt[:, None] - centers_pt[None, :], axis=2) - (radii_pt[:, None] + radii_pt[None, :])
    np.fill_diagonal(gaps, np.inf)
    first, second = np.unravel_index(np.argmin(gaps), gaps.shape)
    if gaps[first, second] >= 0:
        break
    df.loc[df["cluster"] == cluster_stats.loc[second, "cluster"], "cluster"] = cluster_stats.loc[first, "cluster"]

# KDE density contours — seaborn-distinctive statistical overlay showing point density
sns.kdeplot(data=df, x=LON, y=LAT, levels=6, color=INK_MUTED, alpha=0.2, linewidths=0.9, ax=ax, zorder=1)

# Background layer — individual points at minimal alpha
sns.scatterplot(data=df, x=LON, y=LAT, hue=CATEGORY, palette=category_palette, s=6, alpha=0.08, ax=ax, legend=False)

# Foreground layer — cluster markers sized by count
sns.scatterplot(
    data=cluster_stats,
    x="lon_center",
    y="lat_center",
    size="count",
    size_norm=SIZE_COUNT_RANGE,
    hue="dominant_category",
    palette=category_palette,
    sizes=SIZE_RANGE,
    alpha=0.85,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
    legend=False,
)

# Count labels on clusters
for _, row in cluster_stats.iterrows():
    if row["count"] > 1:
        ax.annotate(
            str(int(row["count"])),
            (row["lon_center"], row["lat_center"]),
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color="#1A1A17" if row["dominant_category"] == category_names[1] else "white",
            zorder=10,
        )

# Category legend
cat_handles = [
    mpatches.Patch(facecolor=category_palette[cat], edgecolor=PAGE_BG, linewidth=0.5, label=cat)
    for cat in category_names
]
cat_legend = ax.legend(
    handles=cat_handles,
    title="Business Type",
    loc="upper left",
    fontsize=8,
    title_fontsize=9,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
cat_legend.get_title().set_color(INK)
for text in cat_legend.get_texts():
    text.set_color(INK_SOFT)

# Size legend — circles drawn at the diameters the cluster markers have, for the smallest, a middle and the largest count
legend_counts = sorted(
    {int(cluster_stats["count"].min()), int(cluster_stats["count"].median()), int(cluster_stats["count"].max())}
)
size_handles = [
    Line2D(
        [0],
        [0],
        marker="o",
        linestyle="",
        markerfacecolor=INK_SOFT,
        markeredgecolor=PAGE_BG,
        markeredgewidth=0.8,
        markersize=float(np.sqrt(marker_area(count))),
        alpha=0.85,
        label=f"{count} pts",
    )
    for count in legend_counts
]
size_legend = ax.legend(
    handles=size_handles,
    title="Cluster Size",
    loc="lower left",
    fontsize=8,
    title_fontsize=9,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelspacing=1.1,
    borderpad=0.9,
)
size_legend.get_title().set_color(INK)
for text in size_legend.get_texts():
    text.set_color(INK_SOFT)
ax.add_artist(cat_legend)

# Summary annotation (lower right, away from size legend)
ax.text(
    0.98,
    0.02,
    f"{n_points} locations · {len(cluster_stats)} clusters",
    transform=ax.transAxes,
    fontsize=7,
    ha="right",
    va="bottom",
    style="italic",
    color=INK_MUTED,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "alpha": 0.85, "edgecolor": INK_SOFT},
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
