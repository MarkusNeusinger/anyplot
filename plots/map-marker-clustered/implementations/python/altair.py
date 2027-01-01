""" anyplot.ai
map-marker-clustered: Clustered Marker Map
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os
import sys


# Remove this script's own directory from sys.path to avoid shadowing the installed altair package
sys.path = [p for p in sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MAP_FILL = "#E8E6DF" if THEME == "light" else "#2A2A27"
MAP_STROKE = "#B8B7B0" if THEME == "light" else "#4A4A44"

IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477"]  # imprint canonical slot order

# Data — store locations across the United States
np.random.seed(42)

# (lat, lon, name, category, stores, (lat_min, lat_max, lon_min, lon_max)): the box is land only,
# so no store falls into an ocean, a gulf or a lake
cities = [
    (40.78, -74.20, "New York", "retail", 60, (40.60, 41.00, -74.60, -73.90)),
    (34.05, -118.00, "Los Angeles", "retail", 50, (33.80, 34.30, -118.30, -117.70)),
    (41.88, -87.95, "Chicago", "food", 55, (41.60, 42.10, -88.30, -87.72)),
    (29.80, -95.40, "Houston", "food", 45, (29.55, 30.20, -95.90, -95.00)),
    (33.45, -112.07, "Phoenix", "services", 40, (33.00, 33.90, -112.45, -111.60)),
    (39.74, -104.99, "Denver", "services", 30, (39.40, 40.10, -105.40, -104.60)),
    (47.55, -122.00, "Seattle", "retail", 35, (47.30, 47.90, -122.30, -121.70)),
    (25.80, -80.40, "Miami", "food", 25, (25.60, 26.00, -80.50, -80.30)),
    (42.40, -71.30, "Boston", "retail", 45, (42.20, 42.60, -71.50, -71.10)),
    (38.90, -77.20, "Washington DC", "services", 30, (38.70, 39.10, -77.40, -76.95)),
    (32.78, -96.80, "Dallas", "food", 20, (32.40, 33.20, -97.30, -96.50)),
    (33.75, -84.39, "Atlanta", "services", 16, (33.40, 34.10, -84.80, -84.10)),
    (44.98, -93.27, "Minneapolis", "retail", 12, (44.70, 45.30, -93.60, -93.00)),
    (39.10, -94.58, "Kansas City", "food", 8, (38.80, 39.40, -94.90, -94.30)),
    (40.76, -111.89, "Salt Lake City", "services", 6, (40.50, 41.00, -112.10, -111.70)),
    (35.08, -106.65, "Albuquerque", "retail", 3, (34.90, 35.30, -106.90, -106.55)),
    (36.16, -86.78, "Nashville", "food", 2, (36.00, 36.40, -87.00, -86.60)),
    (42.33, -83.05, "Detroit", "services", 1, (42.20, 42.50, -83.30, -82.90)),
    (37.55, -97.33, "Wichita", "retail", 1, (37.40, 37.80, -97.60, -97.10)),
    (35.47, -97.52, "Oklahoma City", "food", 1, (35.30, 35.70, -97.80, -97.30)),
    (36.75, -119.77, "Fresno", "services", 1, (36.60, 36.90, -119.95, -119.60)),
]

lats, lons, store_labels, cats = [], [], [], []
for lat0, lon0, _, category, stores, (lat_min, lat_max, lon_min, lon_max) in cities:
    for _ in range(stores):
        while True:  # redraw until the store sits inside its land box
            lat, lon = lat0 + np.random.normal(0, 0.3), lon0 + np.random.normal(0, 0.3)
            if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
                break
        lats.append(lat)
        lons.append(lon)
        cats.append(category)
        store_labels.append(f"Store {len(lats)}")

df = pd.DataFrame({"lat": lats, "lon": lons, "label": store_labels, "category": cats})

# Grid-based clustering — no external geo-dependencies
grid_size = 3.0  # degrees
df["lat_bin"] = (df["lat"] / grid_size).round() * grid_size
df["lon_bin"] = (df["lon"] / grid_size).round() * grid_size

cluster_summary = (
    df.groupby(["lat_bin", "lon_bin"])
    .agg(
        lat=("lat", "mean"),
        lon=("lon", "mean"),
        count=("label", "count"),
        dominant_category=("category", lambda x: x.mode().iloc[0]),
    )
    .reset_index()
)

# Spider-line data: one segment per store from its cluster centroid to the store itself,
# used in the HTML to reveal member locations on cluster hover
cluster_centers = cluster_summary[["lat_bin", "lon_bin", "lat", "lon"]].rename(columns={"lat": "clat", "lon": "clon"})
df_linked = df.merge(cluster_centers, on=["lat_bin", "lon_bin"])
df_linked["link_id"] = "lk" + df_linked.index.astype(str)
link_keys = ["lat_bin", "lon_bin", "link_id"]
df_lines = pd.concat(
    [
        df_linked[link_keys + ["clat", "clon"]].rename(columns={"clat": "lat", "clon": "lon"}),
        df_linked[link_keys + ["lat", "lon"]],
    ],
    ignore_index=True,
)

# US states basemap (Vega CDN)
us_10m_url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/us-10m.json"
states = alt.topo_feature(us_10m_url, "states")

# Click on a cluster zooms the projection onto it; double-click returns to the full view
cluster_click = alt.selection_point(
    fields=["lon", "lat"], on="click", clear="dblclick", empty=False, name="cluster_click"
)
store = "data('cluster_click_store')"
clicked = f"length({store}) > 0"
projection = {
    "type": "albers",
    "rotate": [96, 0, 0],
    "parallels": [29.5, 45.5],
    "center": alt.expr(f"{clicked} ? [{store}[0].values[0] + 96, {store}[0].values[1]] : [-0.6, 38.4]"),
    "scale": alt.expr(f"{clicked} ? 3600 : 820"),
    "translate": [400, 203],
}

background = alt.Chart(states).mark_geoshape(fill=MAP_FILL, stroke=MAP_STROKE, strokeWidth=0.5).project(**projection)

category_colors = alt.Scale(domain=["retail", "food", "services"], range=[IMPRINT[0], IMPRINT[1], IMPRINT[2]])

# Hover selection on cluster circles — gates spider lines and member-point reveal
cluster_hover = alt.selection_point(fields=["lat_bin", "lon_bin"], on="mouseover", empty=False)

# Spider lines from cluster centroid to each member point (HTML interactive layer)
spider_lines = (
    alt.Chart(df_lines)
    .mark_line(strokeWidth=0.8, opacity=0.5, color=INK_SOFT)
    .encode(longitude="lon:Q", latitude="lat:Q", detail="link_id:N")
    .transform_filter(cluster_hover)
    .project(**projection)
)

# Individual member points revealed when their parent cluster is hovered
hover_points = (
    alt.Chart(df_linked)
    .mark_circle(size=25, opacity=0.75, stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        longitude="lon:Q",
        latitude="lat:Q",
        color=alt.Color("category:N", scale=category_colors),
        tooltip=[
            alt.Tooltip("label:N", title="Store"),
            alt.Tooltip("category:N", title="Type"),
            alt.Tooltip("lat:Q", title="Lat", format=".3f"),
            alt.Tooltip("lon:Q", title="Lon", format=".3f"),
        ],
    )
    .transform_filter(cluster_hover)
    .project(**projection)
)

clusters = (
    alt.Chart(cluster_summary)
    .mark_circle(opacity=0.85, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        longitude="lon:Q",
        latitude="lat:Q",
        size=alt.Size("count:Q", scale=alt.Scale(type="sqrt", range=[40, 700]), legend=None),
        color=alt.Color("dominant_category:N", scale=category_colors, title="Category"),
        tooltip=[
            alt.Tooltip("count:Q", title="Locations"),
            alt.Tooltip("dominant_category:N", title="Type"),
            alt.Tooltip("lat:Q", title="Latitude", format=".2f"),
            alt.Tooltip("lon:Q", title="Longitude", format=".2f"),
        ],
    )
    .add_params(cluster_hover, cluster_click)
    .project(**projection)
)

# Count labels — near-white text is readable on all Imprint palette marker colors
count_labels = (
    alt.Chart(cluster_summary[cluster_summary["count"] > 1])
    .mark_text(fontSize=10, fontWeight="bold", color="#FFFDF6")
    .encode(longitude="lon:Q", latitude="lat:Q", text="count:Q")
    .project(**projection)
)

TITLE = "map-marker-clustered · python · altair · anyplot.ai"

chart = (
    (background + spider_lines + hover_points + clusters + count_labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            text=TITLE,
            subtitle=f"{len(df)} US store locations · hover a cluster for member spider lines, click to zoom (size = count)",
            fontSize=16,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="start",
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        symbolSize=150,
        padding=8,
        orient="bottom-right",
    )
)

# Save PNG: autosize "fit" makes the whole chart exactly 800x450, so scale 4 gives 3200x1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Save HTML — interactive: hover cluster circles to reveal spider lines + member points
chart.save(f"plot-{THEME}.html")
