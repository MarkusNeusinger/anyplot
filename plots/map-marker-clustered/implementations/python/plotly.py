""" anyplot.ai
map-marker-clustered: Clustered Marker Map
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LAT = "lat"  # role: lat
LON = "lon"  # role: lon
LABEL = "label"  # role: label
CATEGORY = "Store category"  # role: category
METRO = "Metro area"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("stores.csv")
np.random.seed(42)
cities = {
    "New York": (40.7128, -74.0060, 80, "Clothing"),
    "Los Angeles": (34.0522, -118.2437, 60, "Grocery"),
    "Chicago": (41.8781, -87.6298, 50, "Hardware"),
    "Houston": (29.7604, -95.3698, 40, "Electronics"),
    "Phoenix": (33.4484, -112.0740, 35, "Grocery"),
    "Seattle": (47.6062, -122.3321, 30, "Electronics"),
    "Denver": (39.7392, -104.9903, 25, "Hardware"),
    "Miami": (25.7617, -80.1918, 45, "Clothing"),
    "Atlanta": (33.7490, -84.3880, 35, "Grocery"),
    "Boston": (42.3601, -71.0589, 40, "Clothing"),
}
categories = ["Clothing", "Grocery", "Hardware", "Electronics"]
lats, lons, labels, metros, cats = [], [], [], [], []
for city, (lat, lon, count, lead) in cities.items():
    # each metro stocks mostly one category, the rest is mixed
    weights = [0.55 if c == lead else 0.15 for c in categories]
    for _ in range(count):
        lats.append(lat + np.random.normal(0, 0.15))
        lons.append(lon + np.random.normal(0, 0.15))
        labels.append(f"Store #{len(labels) + 1} - {city}")
        metros.append(city)
        cats.append(np.random.choice(categories, p=weights))
df = pd.DataFrame({LAT: lats, LON: lons, LABEL: labels, METRO: metros, CATEGORY: cats})

# Plot
# NASA GIBS Blue Marble tiles (no place labels), drawn translucent over the page color in both themes
TILES = (
    "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/"
    "GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg"
)
# Cluster disc sizes by store count: below 41, 41-80, 81 and up
CLUSTER_STEPS = [41, 81]
CLUSTER_SIZES = [22, 32, 44]
groups = [c for c in categories if c in set(df[CATEGORY])]
group_colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}
n_stores = len(df)

# Dominant category of each metro area: its cluster takes that category's colour
dominant = df.groupby(METRO)[CATEGORY].agg(lambda s: s.value_counts().idxmax())
df["dominant"] = df[METRO].map(dominant)

fig = go.Figure()
for g in groups:
    rows = df[df["dominant"] == g]
    fig.add_trace(
        go.Scattermap(
            lat=rows[LAT],
            lon=rows[LON],
            mode="markers",
            marker={"size": 12, "color": [group_colors[c] for c in rows[CATEGORY]], "opacity": 0.9},
            text=rows[LABEL],
            customdata=rows[CATEGORY],
            hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
            showlegend=False,
            cluster={
                "enabled": True,
                "maxzoom": 10,
                "step": CLUSTER_STEPS,
                "size": CLUSTER_SIZES,
                "color": group_colors[g],
                "opacity": 1,
            },
        )
    )
# Legend entries for the per-store category colours that appear once clusters expand
for g in groups:
    fig.add_trace(
        go.Scattermap(lat=[None], lon=[None], mode="markers", marker={"size": 12, "color": group_colors[g]}, name=g)
    )

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": "Retail Store Locations · map-marker-clustered · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    map={
        "style": {
            "version": 8,
            "sources": {},
            "layers": [{"id": "page", "type": "background", "paint": {"background-color": PAGE_BG}}],
        },
        "layers": [{"below": "traces", "sourcetype": "raster", "source": [TILES], "opacity": 0.45}],
        "center": {"lat": 37.5, "lon": -96.0},
        "zoom": 2.75,
    },
    legend={
        "title": {"text": "Category (cluster = dominant)", "font": {"size": 12, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.97,
        "y": 0.45,
        "xanchor": "right",
        "yanchor": "top",
    },
    margin={"l": 20, "r": 20, "t": 50, "b": 20},
)

fig.add_annotation(
    x=0.01,
    y=0.04,
    xref="paper",
    yref="paper",
    text=f"<b>{n_stores} stores</b> · cluster number = stores grouped<br>zoom in (HTML) to expand clusters",
    showarrow=False,
    font={"size": 11, "color": INK_SOFT},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=5,
    align="left",
    xanchor="left",
    yanchor="bottom",
)

fig.add_annotation(
    x=0.99,
    y=0.02,
    xref="paper",
    yref="paper",
    text="Imagery: NASA GIBS",
    showarrow=False,
    font={"size": 11, "color": INK_SOFT},
    xanchor="right",
    yanchor="bottom",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
