"""anyplot.ai
heatmap-geographic: Geographic Heatmap for Spatial Density
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Imprint palette: continuous single-polarity ramp for fields (colored cells that fill the plot)
IMPRINT_SEQ = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Basemap: USGS The National Map topographic tiles, the same in both themes, drawn translucent over the page color
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
TILE_CREDIT = "Basemap: USGS The National Map"

# Columns: set these to your table's column names
LATITUDE = "Latitude"  # role: latitude
LONGITUDE = "Longitude"  # role: longitude
INTENSITY = "Trips per hour"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("stations.csv")
# Bike-share stations around Chicago: (lat, lon, spread in degrees, stations, mean trips per hour)
rng = np.random.default_rng(42)
hotspots = [
    (41.882, -87.628, 0.007, 170, 38),  # The Loop
    (41.909, -87.680, 0.006, 90, 24),  # Wicker Park
    (41.921, -87.651, 0.006, 110, 28),  # Lincoln Park
    (41.794, -87.591, 0.005, 80, 22),  # Hyde Park
    (41.885, -87.784, 0.005, 60, 18),  # Oak Park
]
# Lake Michigan shoreline as (latitude, longitude) pairs from south to north; stations stay west of it
shore_lat = np.array([41.78, 41.80, 41.84, 41.88, 41.90, 41.93, 41.95])
shore_lon = np.array([-87.575, -87.573, -87.608, -87.612, -87.619, -87.634, -87.640])


def on_land(lat, lon):
    return lon < np.interp(lat, shore_lat, shore_lon) - 0.002


parts = []
for lat, lon, spread, n, level in hotspots:
    cand = pd.DataFrame(
        {
            LATITUDE: rng.normal(lat, spread, 3 * n),
            LONGITUDE: rng.normal(lon, spread * 1.3, 3 * n),
            INTENSITY: rng.normal(level, level * 0.12, 3 * n),
        }
    )
    parts.append(cand[on_land(cand[LATITUDE], cand[LONGITUDE])].head(n))
scattered = pd.DataFrame(
    {
        LATITUDE: rng.uniform(41.78, 41.95, 600),
        LONGITUDE: rng.uniform(-87.80, -87.58, 600),
        INTENSITY: rng.uniform(2, 12, 600),
    }
)
parts.append(scattered[on_land(scattered[LATITUDE], scattered[LONGITUDE])].head(90))
df = pd.concat(parts, ignore_index=True)
df[INTENSITY] = df[INTENSITY].clip(2, 60).round(1)

# Plot
fig = go.Figure(
    go.Densitymap(
        lat=df[LATITUDE],
        lon=df[LONGITUDE],
        z=df[INTENSITY],
        radius=16,
        zmin=0,
        zmax=df[INTENSITY].sum() / 65,
        colorscale=IMPRINT_SEQ,
        opacity=0.8,
        colorbar={
            "title": {"text": INTENSITY, "font": {"size": 12, "color": INK}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "len": 0.6,
            "thickness": 14,
        },
        hovertemplate=f"{LATITUDE}: %{{lat:.4f}}<br>{LONGITUDE}: %{{lon:.4f}}<br>{INTENSITY}: %{{z:.1f}}<extra></extra>",
    )
)

fig.update_layout(
    autosize=False,
    title={
        "text": "Bike-Share Station Density · heatmap-geographic · python · plotly · anyplot.ai",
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
        "layers": [
            {
                "sourcetype": "raster",
                "source": [TILE_URL],
                "below": "traces",
                "opacity": 0.55 if THEME == "light" else 0.3,
            }
        ],
        "center": {
            "lat": (df[LATITUDE].min() + df[LATITUDE].max()) / 2,
            "lon": (df[LONGITUDE].min() + df[LONGITUDE].max()) / 2,
        },
        "zoom": 10.2,
    },
    annotations=[
        {
            "text": TILE_CREDIT,
            "xref": "paper",
            "yref": "paper",
            "x": 0.01,
            "y": 0.01,
            "xanchor": "left",
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 10, "color": INK_SOFT},
            "bgcolor": ELEVATED_BG,
            "borderpad": 3,
        }
    ],
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 10, "r": 10, "t": 50, "b": 10},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
