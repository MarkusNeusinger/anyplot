"""anyplot.ai
map-marker-clustered: Clustered Marker Map
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-23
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

# Data: replace this block with your own table, for example df = pd.read_csv("stores.csv")
np.random.seed(42)
cities = {
    "New York": (40.7128, -74.0060, 80),
    "Los Angeles": (34.0522, -118.2437, 60),
    "Chicago": (41.8781, -87.6298, 50),
    "Houston": (29.7604, -95.3698, 40),
    "Phoenix": (33.4484, -112.0740, 35),
    "Seattle": (47.6062, -122.3321, 30),
    "Denver": (39.7392, -104.9903, 25),
    "Miami": (25.7617, -80.1918, 45),
    "Atlanta": (33.7490, -84.3880, 35),
    "Boston": (42.3601, -71.0589, 40),
}
categories = ["Electronics", "Grocery", "Clothing", "Hardware"]
lats, lons, labels, cats = [], [], [], []
for city, (lat, lon, count) in cities.items():
    for _ in range(count):
        lats.append(lat + np.random.normal(0, 0.15))
        lons.append(lon + np.random.normal(0, 0.15))
        labels.append(f"Store #{len(labels) + 1} - {city}")
        cats.append(np.random.choice(categories))
df = pd.DataFrame({LAT: lats, LON: lons, LABEL: labels, CATEGORY: cats})

# Plot
map_style = "carto-positron" if THEME == "light" else "carto-darkmatter"
groups = list(dict.fromkeys(df[CATEGORY]))
group_colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}
n_stores = len(df)

# Cluster colour: Imprint field-ramp stop, so the count printed on it stays legible
cluster_color = "#66E2B2" if THEME == "light" else "#CDD9FF"

fig = go.Figure()
fig.add_trace(
    go.Scattermap(
        lat=df[LAT],
        lon=df[LON],
        mode="markers",
        marker={"size": 12, "color": [group_colors[g] for g in df[CATEGORY]], "opacity": 0.9},
        text=df[LABEL],
        customdata=df[CATEGORY],
        hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
        showlegend=False,
        cluster={"enabled": True, "maxzoom": 10, "size": 20, "color": cluster_color, "opacity": 0.9},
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
    map={"style": map_style, "center": {"lat": 37.5, "lon": -96.0}, "zoom": 2.75},
    legend={
        "title": {"text": "Stores when expanded", "font": {"size": 12, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.99,
        "y": 0.99,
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

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
