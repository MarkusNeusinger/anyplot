"""anyplot.ai
heatmap-geographic: Geographic Heatmap for Spatial Density
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LAND_FILL = "#ECEADF" if THEME == "light" else "#242420"
LAND_STROKE = "#B0AEA2" if THEME == "light" else "#6A6A60"

# Imprint sequential ramp for fields: (position, hex) stops, low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
SMOOTHING = 0.12  # kernel bandwidth as a share of the table's latitude spread (about 0.7° here; a larger share merges neighbouring cities)
CELL_PX = 2  # edge of one density cell in map pixels at the opening scale
MAP_W, MAP_H = 592, 400  # fixed plot area of the map in chart pixels
TRIP_SPREAD = 0.1  # scatter of the trips around their city, in degrees
CUTOFF = 0.03  # cells below this share of the peak density stay uncolored so the basemap shows

# Columns: set these to your table's column names
LATITUDE = "Latitude (°N)"  # role: latitude
LONGITUDE = "Longitude (°E)"  # role: longitude
WEIGHT = "Bike-share trips (weight)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
rng = np.random.default_rng(42)
cities = [
    # (lat, lon, n_points, weight_base)
    (51.5, -0.1, 80, 1.5),  # London
    (48.9, 2.3, 70, 1.4),  # Paris
    (52.5, 13.4, 55, 1.2),  # Berlin
    (40.4, -3.7, 50, 1.1),  # Madrid
    (41.9, 12.5, 45, 1.0),  # Rome
    (48.2, 16.4, 35, 0.9),  # Vienna
    (52.4, 4.9, 40, 1.0),  # Amsterdam
    (50.8, 4.4, 35, 0.9),  # Brussels
    (52.2, 21.0, 40, 0.8),  # Warsaw
    (50.1, 14.4, 30, 0.8),  # Prague
    (59.3, 18.1, 30, 0.7),  # Stockholm
    (48.1, 11.6, 35, 0.9),  # Munich
    (45.5, 9.2, 40, 1.0),  # Milan
    (41.4, 2.2, 45, 1.0),  # Barcelona
    (38.7, -9.1, 30, 0.8),  # Lisbon
]
parts = [
    pd.DataFrame(
        {
            LATITUDE: rng.normal(lat, TRIP_SPREAD, n),
            LONGITUDE: rng.normal(lon, TRIP_SPREAD, n),
            WEIGHT: rng.exponential(weight, n) * 10,
        }
    )
    for lat, lon, n, weight in cities
]
towns = [  # (lat, lon): smaller inland towns that add a faint background of trips
    (45.8, 4.8), (44.8, -0.6), (43.6, 1.4), (50.9, 7.0), (53.6, 10.0), (50.1, 8.7), (51.3, 12.4), (50.1, 19.9),
    (37.4, -6.0), (45.1, 7.7), (47.4, 8.5), (53.5, -2.2), (52.5, -1.9), (57.7, 12.0), (52.4, 16.9), (47.5, 19.0),
]  # fmt: skip
n_per_town = 12
town_lat, town_lon = np.array(towns).T
parts.append(
    pd.DataFrame(
        {
            LATITUDE: rng.normal(np.repeat(town_lat, n_per_town), TRIP_SPREAD),
            LONGITUDE: rng.normal(np.repeat(town_lon, n_per_town), TRIP_SPREAD),
            WEIGHT: rng.exponential(0.3, len(towns) * n_per_town) * 5,
        }
    )
)
df = pd.concat(parts, ignore_index=True)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
DENSITY = "Relative density (peak = 1)"


def merc_y(lat):
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


# Mercator projection fitted to the data extent plus one degree, inside a fixed MAP_W x MAP_H plot area
lon_lo, lon_hi = df[LONGITUDE].min() - 1, df[LONGITUDE].max() + 1
lat_lo, lat_hi = df[LATITUDE].min() - 1, df[LATITUDE].max() + 1
fit_scale = float(min(MAP_W / np.radians(lon_hi - lon_lo), MAP_H / (merc_y(lat_hi) - merc_y(lat_lo))))
center_lon = (lon_lo + lon_hi) / 2
center_y = (merc_y(lat_lo) + merc_y(lat_hi)) / 2
center_lat = np.degrees(2 * np.arctan(np.exp(center_y)) - np.pi / 2)
zoom = alt.param(name="zoom", value=fit_scale, bind=alt.binding_range(min=200, max=4000, step=20, name="Zoom "))

# Density grid in map coordinates: square cells of CELL_PX pixels at the opening scale, centered on the map center
x_px = np.arange(-MAP_W / 2, MAP_W / 2 + CELL_PX, CELL_PX)
y_px = np.arange(-MAP_H / 2, MAP_H / 2 + CELL_PX, CELL_PX)
lon_edges = center_lon + np.degrees(x_px / fit_scale)
lat_edges = np.degrees(2 * np.arctan(np.exp(center_y + y_px / fit_scale)) - np.pi / 2)

# Weighted Gaussian kernel, equally wide in both map directions (bandwidth = a share of the latitude spread, at the center)
bandwidth = max(SMOOTHING * df[LATITUDE].std(ddof=0), 0.05)  # a single event has no spread: keep it drawn
bw_map = np.radians(bandwidth) / np.cos(np.radians(center_lat))
pts_x = np.radians(df[LONGITUDE].to_numpy() - center_lon)
pts_y = merc_y(df[LATITUDE].to_numpy()) - center_y
cell_x = (x_px[:-1] + CELL_PX / 2) / fit_scale
cell_y = (y_px[:-1] + CELL_PX / 2) / fit_scale
x_w = np.exp(-0.5 * ((cell_x[:, None] - pts_x[None, :]) / bw_map) ** 2)
y_w = np.exp(-0.5 * ((cell_y[:, None] - pts_y[None, :]) / bw_map) ** 2)
density = (y_w * df[WEIGHT].to_numpy()[None, :]) @ x_w.T
density = density / density.max()

# Each cell runs from its own edge to the next one, so neighbours abut on whole pixels
ix, iy = np.meshgrid(np.arange(len(lon_edges) - 1), np.arange(len(lat_edges) - 1))
cells = pd.DataFrame(
    {
        "lon0": lon_edges[ix.ravel()],
        "lon1": lon_edges[ix.ravel() + 1],
        "lat0": lat_edges[iy.ravel()],
        "lat1": lat_edges[iy.ravel() + 1],
        DENSITY: density.ravel(),
    }
)
cells = cells[cells[DENSITY] >= CUTOFF]

countries = alt.topo_feature("https://cdn.jsdelivr.net/npm/vega-datasets@2/data/world-110m.json", "countries")
basemap = alt.Chart(countries).mark_geoshape(fill=LAND_FILL, stroke=LAND_STROKE, strokeWidth=0.6)

density_layer = (
    alt.Chart(cells)
    .mark_rect(stroke=None)
    .encode(
        longitude=alt.Longitude("lon0:Q"),
        latitude=alt.Latitude("lat0:Q"),
        longitude2="lon1:Q",
        latitude2="lat1:Q",
        color=alt.Color(
            DENSITY.translate(ESCAPE),
            type="quantitative",
            title=DENSITY,
            scale=alt.Scale(
                domain=[CUTOFF + p * (1 - CUTOFF) for p, _ in SEQ_FIELDS],
                range=[c for _, c in SEQ_FIELDS],
                interpolate="rgb",
            ),
            legend=alt.Legend(orient="right", gradientLength=220, gradientThickness=16, format=".1f"),
        ),
        opacity=alt.Opacity(
            DENSITY.translate(ESCAPE),
            type="quantitative",
            scale=alt.Scale(type="sqrt", domain=[CUTOFF, 1], range=[0, 0.85], clamp=True),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("lat0:Q", format=".2f", title=LATITUDE),
            alt.Tooltip("lon0:Q", format=".2f", title=LONGITUDE),
            alt.Tooltip(DENSITY.translate(ESCAPE), type="quantitative", format=".2f", title=DENSITY),
        ],
    )
)

chart = (
    alt.layer(basemap, density_layer)
    .project(type="mercator", scale=zoom, center=[center_lon, center_lat])
    .add_params(zoom)
    .properties(
        background=PAGE_BG,
        width=MAP_W,
        height=MAP_H,
        padding={"left": 11, "right": 11, "top": 16, "bottom": 15},
        title=alt.Title(
            "European Bike-Share Trip Density · heatmap-geographic · python · altair · anyplot.ai", fontSize=14
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0, clip=True)
    .configure_title(color=INK, anchor="middle")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        titleColor=INK,
        labelColor=INK_SOFT,
        titleFontSize=12,
        labelFontSize=11,
        padding=8,
        cornerRadius=4,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
