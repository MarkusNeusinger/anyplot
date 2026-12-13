"""anyplot.ai
map-marker-clustered: Clustered Marker Map
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-13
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
N_CLUSTERS = 5  # one cluster marker per metropolitan area

# Columns: set these to your table's column names
LAT = "Latitude (°N)"  # role: lat
LON = "Longitude (°)"  # role: lon
CATEGORY = "Category"  # role: category

# Basemap: simplified West Coast state outlines and the metro areas that name the clusters
state_boundaries = pd.concat(
    [
        pd.DataFrame(
            {
                "lat": [45.5, 49.0, 49.0, 47.5, 46.2, 45.5, 45.5],
                "lon": [-117.0, -117.0, -123.5, -124.7, -124.0, -123.9, -117.0],
                "state": "WA",
            }
        ),
        pd.DataFrame(
            {
                "lat": [42.0, 45.5, 45.5, 44.0, 42.0, 42.0],
                "lon": [-117.0, -117.0, -123.9, -124.3, -124.5, -117.0],
                "state": "OR",
            }
        ),
        pd.DataFrame(
            {
                "lat": [42.0, 40.5, 38.0, 36.0, 34.5, 33.5, 32.5, 32.5, 42.0],
                "lon": [-124.4, -124.4, -123.0, -121.9, -120.5, -118.0, -117.1, -114.6, -114.6],
                "state": "CA",
            }
        ),
    ],
    ignore_index=True,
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
df = pd.DataFrame({LAT: lats, LON: lons, CATEGORY: cats})

# Plot
# Hierarchical clustering merges nearby points into N_CLUSTERS groups
Z = linkage(df[[LAT, LON]].values, method="ward")
df["cluster"] = fcluster(Z, t=N_CLUSTERS, criterion="maxclust")

cluster_markers = (
    df.groupby("cluster")
    .agg(
        lat=(LAT, "mean"), lon=(LON, "mean"), count=("cluster", "size"), category=(CATEGORY, lambda x: x.mode().iloc[0])
    )
    .reset_index()
)
cluster_markers["label"] = cluster_markers["count"].astype(str)

# Most frequent category gets the first Imprint slot
groups = df[CATEGORY].value_counts().index.tolist()
category_colors = dict(zip(groups, IMPRINT_PALETTE, strict=False))
shown_groups = [g for g in groups if g in set(cluster_markers["category"])]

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
