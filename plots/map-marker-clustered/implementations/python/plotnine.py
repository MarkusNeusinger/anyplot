""" anyplot.ai
map-marker-clustered: Clustered Marker Map
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_size_continuous,
    theme,
)
from scipy.cluster.hierarchy import fcluster, linkage


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, assigned to categories in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MERGE_DISTANCE = 0.5  # points closer than this (degrees, about 50 km) merge into one cluster marker

# Columns: set these to your table's column names
LAT = "Latitude (°N)"  # role: lat
LON = "Longitude (°)"  # role: lon
CATEGORY = "Category"  # role: category

# Basemap: state outlines (lon, lat) from Natural Earth 1:50m admin-1 boundaries (public domain, naturalearthdata.com),
# simplified to about 280 points; the five metro areas name the clusters
STATE_OUTLINES = {
    "WA": [
        (-122.79, 48.99),
        (-117.04, 48.99),
        (-117.04, 46.40),
        (-116.94, 46.23),
        (-116.92, 46.16),
        (-116.95, 46.12),
        (-116.90, 46.00),
        (-119.02, 46.00),
        (-119.18, 45.95),
        (-119.43, 45.93),
        (-119.93, 45.84),
        (-120.35, 45.73),
        (-121.05, 45.64),
        (-121.18, 45.64),
        (-121.24, 45.69),
        (-121.40, 45.71),
        (-121.66, 45.72),
        (-121.88, 45.69),
        (-122.09, 45.60),
        (-122.20, 45.59),
        (-122.65, 45.63),
        (-122.73, 45.67),
        (-122.84, 45.98),
        (-122.94, 46.11),
        (-123.04, 46.16),
        (-123.12, 46.18),
        (-123.22, 46.15),
        (-123.46, 46.27),
        (-123.65, 46.27),
        (-123.69, 46.30),
        (-123.90, 46.27),
        (-123.96, 46.30),
        (-124.07, 46.28),
        (-124.04, 46.61),
        (-123.95, 46.43),
        (-123.89, 46.66),
        (-124.07, 46.74),
        (-124.11, 46.86),
        (-123.84, 46.96),
        (-124.11, 47.04),
        (-124.14, 46.95),
        (-124.20, 47.21),
        (-124.31, 47.40),
        (-124.38, 47.66),
        (-124.46, 47.78),
        (-124.62, 47.90),
        (-124.66, 47.97),
        (-124.71, 48.38),
        (-123.98, 48.17),
        (-123.29, 48.12),
        (-123.16, 48.15),
        (-122.97, 48.07),
        (-122.78, 48.14),
        (-122.66, 47.88),
        (-122.78, 47.74),
        (-122.80, 47.74),
        (-122.82, 47.79),
        (-123.05, 47.55),
        (-123.14, 47.39),
        (-123.10, 47.35),
        (-122.92, 47.41),
        (-123.07, 47.40),
        (-123.05, 47.48),
        (-122.98, 47.56),
        (-122.81, 47.66),
        (-122.61, 47.84),
        (-122.59, 47.93),
        (-122.53, 47.92),
        (-122.52, 47.77),
        (-122.63, 47.69),
        (-122.61, 47.62),
        (-122.68, 47.61),
        (-122.56, 47.46),
        (-122.58, 47.29),
        (-122.65, 47.28),
        (-122.71, 47.32),
        (-122.77, 47.22),
        (-122.83, 47.34),
        (-122.92, 47.29),
        (-123.03, 47.14),
        (-122.81, 47.15),
        (-122.70, 47.11),
        (-122.60, 47.17),
        (-122.54, 47.28),
        (-122.42, 47.31),
        (-122.35, 47.37),
        (-122.37, 47.60),
        (-122.41, 47.65),
        (-122.38, 47.72),
        (-122.40, 47.78),
        (-122.24, 48.01),
        (-122.42, 48.18),
        (-122.39, 48.08),
        (-122.52, 48.16),
        (-122.52, 48.23),
        (-122.40, 48.27),
        (-122.41, 48.29),
        (-122.54, 48.41),
        (-122.67, 48.47),
        (-122.63, 48.50),
        (-122.50, 48.51),
        (-122.51, 48.67),
        (-122.56, 48.78),
        (-122.65, 48.76),
        (-122.69, 48.79),
        (-122.79, 48.99),
    ],
    "OR": [
        (-120.00, 42.00),
        (-124.23, 42.00),
        (-124.36, 42.12),
        (-124.42, 42.38),
        (-124.41, 42.58),
        (-124.54, 42.81),
        (-124.35, 43.34),
        (-124.20, 43.42),
        (-124.29, 43.41),
        (-124.15, 43.69),
        (-124.10, 44.33),
        (-124.05, 44.43),
        (-124.06, 44.78),
        (-123.93, 45.58),
        (-123.96, 45.84),
        (-123.95, 46.14),
        (-123.99, 46.22),
        (-123.91, 46.18),
        (-123.67, 46.18),
        (-123.52, 46.22),
        (-123.32, 46.14),
        (-123.12, 46.18),
        (-123.04, 46.16),
        (-122.94, 46.11),
        (-122.84, 45.98),
        (-122.73, 45.67),
        (-122.65, 45.63),
        (-122.20, 45.59),
        (-122.09, 45.60),
        (-121.88, 45.69),
        (-121.66, 45.72),
        (-121.40, 45.71),
        (-121.24, 45.69),
        (-121.18, 45.64),
        (-121.05, 45.64),
        (-120.35, 45.73),
        (-119.93, 45.84),
        (-119.43, 45.93),
        (-119.18, 45.95),
        (-119.02, 46.00),
        (-116.90, 46.00),
        (-116.76, 45.87),
        (-116.52, 45.72),
        (-116.48, 45.64),
        (-116.55, 45.46),
        (-116.74, 45.17),
        (-116.86, 44.91),
        (-117.20, 44.44),
        (-117.20, 44.34),
        (-117.14, 44.29),
        (-116.95, 44.25),
        (-116.91, 44.20),
        (-117.02, 43.81),
        (-117.02, 42.00),
        (-120.00, 42.00),
    ],
    "CA": [
        (-114.61, 34.99),
        (-114.61, 34.91),
        (-114.56, 34.79),
        (-114.40, 34.59),
        (-114.37, 34.49),
        (-114.13, 34.32),
        (-114.13, 34.29),
        (-114.42, 34.05),
        (-114.51, 33.90),
        (-114.52, 33.61),
        (-114.60, 33.47),
        (-114.70, 33.42),
        (-114.70, 33.17),
        (-114.65, 33.07),
        (-114.49, 32.98),
        (-114.47, 32.91),
        (-114.52, 32.77),
        (-114.58, 32.73),
        (-114.84, 32.70),
        (-117.13, 32.53),
        (-117.14, 32.65),
        (-117.18, 32.69),
        (-117.24, 32.66),
        (-117.26, 32.94),
        (-117.32, 33.10),
        (-117.47, 33.30),
        (-118.08, 33.72),
        (-118.26, 33.76),
        (-118.29, 33.71),
        (-118.41, 33.74),
        (-118.39, 33.86),
        (-118.51, 34.02),
        (-118.83, 34.02),
        (-119.14, 34.11),
        (-119.24, 34.16),
        (-119.27, 34.26),
        (-119.61, 34.42),
        (-119.71, 34.40),
        (-120.05, 34.47),
        (-120.48, 34.47),
        (-120.64, 34.58),
        (-120.62, 34.81),
        (-120.66, 34.95),
        (-120.63, 35.08),
        (-120.66, 35.12),
        (-120.86, 35.21),
        (-120.88, 35.27),
        (-120.86, 35.37),
        (-120.90, 35.43),
        (-121.02, 35.48),
        (-121.14, 35.61),
        (-121.28, 35.68),
        (-121.34, 35.79),
        (-121.66, 36.15),
        (-121.88, 36.33),
        (-121.92, 36.57),
        (-121.79, 36.73),
        (-121.81, 36.85),
        (-121.88, 36.94),
        (-122.16, 36.99),
        (-122.39, 37.21),
        (-122.41, 37.37),
        (-122.50, 37.54),
        (-122.51, 37.77),
        (-122.45, 37.80),
        (-122.38, 37.79),
        (-122.37, 37.66),
        (-122.30, 37.59),
        (-122.17, 37.50),
        (-122.07, 37.48),
        (-122.39, 37.96),
        (-122.31, 38.01),
        (-122.09, 38.05),
        (-121.53, 38.06),
        (-121.63, 38.08),
        (-121.88, 38.08),
        (-122.03, 38.12),
        (-122.15, 38.07),
        (-122.39, 38.14),
        (-122.48, 38.11),
        (-122.49, 37.95),
        (-122.47, 37.84),
        (-122.52, 37.83),
        (-122.93, 38.06),
        (-123.00, 37.99),
        (-122.97, 38.10),
        (-122.98, 38.23),
        (-122.88, 38.12),
        (-122.91, 38.20),
        (-123.05, 38.31),
        (-123.12, 38.45),
        (-123.29, 38.54),
        (-123.70, 38.91),
        (-123.72, 39.11),
        (-123.82, 39.37),
        (-123.78, 39.51),
        (-123.83, 39.78),
        (-124.11, 40.09),
        (-124.32, 40.25),
        (-124.36, 40.37),
        (-124.37, 40.49),
        (-124.28, 40.71),
        (-124.25, 40.74),
        (-124.22, 40.70),
        (-124.19, 40.77),
        (-124.22, 40.79),
        (-124.13, 40.97),
        (-124.14, 41.16),
        (-124.07, 41.38),
        (-124.12, 41.62),
        (-124.16, 41.72),
        (-124.24, 41.79),
        (-124.21, 41.89),
        (-124.23, 42.00),
        (-120.00, 42.00),
        (-120.00, 39.00),
        (-118.13, 37.69),
        (-114.61, 34.99),
    ],
}
state_boundaries = pd.DataFrame(
    [(state, lon, lat) for state, ring in STATE_OUTLINES.items() for lon, lat in ring], columns=["state", "lon", "lat"]
)
city_centers = {
    "Seattle": (47.6, -122.3),
    "Portland": (45.5, -122.7),
    "San Francisco": (37.8, -122.4),
    "Los Angeles": (34.1, -118.2),
    "San Diego": (32.7, -117.2),
}

# Data: replace this block with your own table, for example df = pd.read_csv("stores.csv")
np.random.seed(42)
# Per-city weighted categories ensure each cluster has a visually distinct dominant color
category_types = ["Retail", "Restaurant", "Service", "Entertainment"]
city_weights = {
    "Seattle": [0.70, 0.10, 0.10, 0.10],
    "Portland": [0.10, 0.70, 0.10, 0.10],
    "San Francisco": [0.10, 0.10, 0.70, 0.10],
    "Los Angeles": [0.10, 0.10, 0.10, 0.70],
    "San Diego": [0.70, 0.10, 0.10, 0.10],
}
lats, lons, cats = [], [], []
for _ in range(300):
    city = np.random.choice(list(city_centers.keys()))
    clat, clon = city_centers[city]
    lats.append(clat + np.random.normal(0, 0.04))
    lons.append(clon + np.random.normal(0, 0.04))
    cats.append(np.random.choice(category_types, p=city_weights[city]))
# Single stores in towns between the metro areas: too far from any neighbour to join a cluster
towns = [
    (47.66, -117.43),
    (46.60, -120.51),
    (44.05, -123.09),
    (44.06, -121.31),
    (42.33, -122.87),
    (40.59, -122.39),
    (38.58, -121.49),
    (37.96, -121.29),
    (36.74, -119.79),
    (35.37, -119.02),
    (34.42, -119.70),
    (33.83, -116.55),
]
town_rng = np.random.default_rng(7)
for tlat, tlon in towns:
    lats.append(tlat + town_rng.normal(0, 0.03))
    lons.append(tlon + town_rng.normal(0, 0.03))
    cats.append(town_rng.choice(category_types))
df = pd.DataFrame({LAT: lats, LON: lons, CATEGORY: cats})

# Plot
# Single-linkage clustering merges points within MERGE_DISTANCE of a neighbour; isolated points stay alone
Z = linkage(df[[LAT, LON]].values, method="single")
df["cluster"] = fcluster(Z, t=MERGE_DISTANCE, criterion="distance")

cluster_markers = (
    df.groupby("cluster")
    .agg(
        lat=(LAT, "mean"), lon=(LON, "mean"), count=("cluster", "size"), category=(CATEGORY, lambda x: x.mode().iloc[0])
    )
    .reset_index()
)
cluster_markers["label"] = cluster_markers["count"].astype(str)
single_stores = cluster_markers[cluster_markers["count"] == 1]
cluster_markers = cluster_markers[cluster_markers["count"] > 1]

# Most frequent category gets the first Imprint slot
groups = df[CATEGORY].value_counts().index.tolist()
category_colors = dict(zip(groups, IMPRINT_PALETTE, strict=False))
shown_groups = [g for g in groups if g in set(cluster_markers["category"]) | set(single_stores["category"])]

# City names sit where no basemap line passes: over the ocean, or on open land
label_offsets = {  # city: (dlat, dlon, horizontal alignment)
    "Seattle": (0.0, 0.8, "left"),
    "Portland": (-0.9, 0.0, "center"),
    "San Francisco": (0.0, -0.8, "right"),
    "Los Angeles": (0.9, 0.0, "center"),
    "San Diego": (0.0, -0.8, "right"),
}
city_label_df = pd.DataFrame(
    [
        {
            "lat": lat + label_offsets[city][0],
            "lon": lon + label_offsets[city][1],
            "name": city,
            "ha": label_offsets[city][2],
        }
        for city, (lat, lon) in city_centers.items()
    ]
)

plot = (
    ggplot(cluster_markers, aes(x="lon", y="lat"))
    + geom_path(
        data=state_boundaries, mapping=aes(x="lon", y="lat", group="state"), color=INK_SOFT, size=0.4, alpha=0.5
    )
    + [
        geom_text(
            data=city_label_df[city_label_df["ha"] == ha],
            mapping=aes(x="lon", y="lat", label="name"),
            color=INK_SOFT,
            size=9,
            ha=ha,
            va="center",
        )
        for ha in ["left", "center", "right"]
    ]
    + geom_point(data=single_stores, mapping=aes(x="lon", y="lat", color="category"), size=2.2, alpha=0.95, stroke=0.6)
    + geom_point(aes(size="count", color="category"), alpha=0.9, stroke=1.2)
    + geom_text(aes(label="label"), size=8, color="white", fontweight="bold")
    + scale_color_manual(values=category_colors, limits=shown_groups, name=CATEGORY)
    + scale_size_continuous(range=(6, 11), name="Points in cluster")
    + coord_fixed(
        ratio=1.0, xlim=(df[LON].min() - 4.4, df[LON].max() + 3.0), ylim=(df[LAT].min() - 1.2, df[LAT].max() + 1.6)
    )
    + labs(title="map-marker-clustered · python · plotnine · anyplot.ai", x=LON, y=LAT)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        panel_border=element_blank(),
        axis_title=element_text(color=INK, size=11),
        axis_text=element_text(color=INK_SOFT, size=9),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        plot_title=element_text(color=INK, size=12, margin={"b": 8}),
        plot_title_position="plot",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_box_margin=8,
        legend_margin=8,
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=9),
        legend_title=element_text(color=INK, size=10),
        legend_position="right",
        legend_box="vertical",
    )
    + guides(
        color=guide_legend(override_aes={"size": 8, "alpha": 1}),
        size=guide_legend(override_aes={"color": INK_SOFT, "alpha": 0.8}),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
