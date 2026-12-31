""" anyplot.ai
hexbin-map-geographic: Hexagonal Binning Map
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
import plotly.figure_factory as ff


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
HEX_BORDER = "rgba(30,30,30,0.7)" if THEME == "light" else "rgba(220,220,220,0.5)"

# Imprint sequential ramp for fields (filled cells on a map)
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Basemap: USGS The National Map topographic tiles, the same in both themes, drawn
# translucent over the page color so the map stays quieter than the hexagons
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
TILE_CREDIT = "Basemap: USGS The National Map"
TILE_OPACITY = 0.55 if THEME == "light" else 0.3  # the light tiles need more fading on the dark page
MAP_STYLE = {
    "version": 8,
    "sources": {"usgs": {"type": "raster", "tiles": [TILE_URL], "tileSize": 256, "maxzoom": 16}},
    "layers": [
        {"id": "page", "type": "background", "paint": {"background-color": PAGE_BG}},
        {"id": "usgs-topo", "type": "raster", "source": "usgs", "paint": {"raster-opacity": TILE_OPACITY}},
    ],
}

# Constants
HEX_COLUMNS = 12  # hexagons across the data extent: fewer for an overview, more for detail

# Columns: set these to your table's column names
LAT = "Latitude"  # role: lat
LON = "Longitude"  # role: lon
FARE = "Fare"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("pickups.csv")
rng = np.random.default_rng(42)
n_points = 5000
# Pickup hotspots on land: Midtown, Upper East Side, Upper West Side, Greenwich Village,
# East Village, Williamsburg, Long Island City, Downtown Brooklyn
cluster_lats = np.array([40.7549, 40.7745, 40.7840, 40.7336, 40.7265, 40.7140, 40.7450, 40.6920])
cluster_lons = np.array([-73.9820, -73.9580, -73.9760, -73.9980, -73.9850, -73.9530, -73.9340, -73.9830])
assignments = rng.choice(8, n_points, p=rng.dirichlet(np.ones(8)))
cluster_fares = rng.uniform(12, 45, 8)  # typical fare level per pickup cluster
df = pd.DataFrame(
    {
        LAT: cluster_lats[assignments] + rng.normal(0, 0.003, n_points),
        LON: cluster_lons[assignments] + rng.normal(0, 0.0035, n_points),
        FARE: cluster_fares[assignments] * rng.lognormal(0, 0.25, n_points),
    }
)

# Plot
df = df.dropna(subset=[LAT, LON, FARE])  # rows without a position or fare cannot be binned
margin = {"l": 40, "r": 40, "t": 55, "b": 20}
map_w, map_h = 800 - margin["l"] - margin["r"], 450 - margin["t"] - margin["b"]

# Web Mercator zoom that fits the point extent into the map area (the helper's own
# estimate rounds down a whole level and leaves the data small in the middle)
mercator_y = np.log(np.tan(np.pi / 4 + np.radians(df[LAT].clip(-85, 85)) / 2))
lon_span = np.radians(df[LON].max() - df[LON].min())
lat_span = mercator_y.max() - mercator_y.min()
zoom = np.log2(min(map_w / lon_span, map_h / lat_span) * 2 * np.pi / 512) - 0.3

# Plotly's hexbin helper bins the points in Web Mercator, builds the hexagon GeoJSON
# and colors each cell by mean fare
fig = ff.create_hexbin_map(
    data_frame=df,
    lat=LAT,
    lon=LON,
    color=FARE,
    agg_func=np.mean,
    nx_hexagon=HEX_COLUMNS,
    min_count=1,
    color_continuous_scale=SEQ_FIELDS,
    opacity=0.75,
    map_style=MAP_STYLE,
    zoom=zoom,
    center={  # middle of the point extent, kept inside Web Mercator's latitude band
        "lat": np.clip((df[LAT].min() + df[LAT].max()) / 2, -85, 85),
        "lon": (df[LON].min() + df[LON].max()) / 2,
    },
)

# Same grid with count and sum, matched to the mean cells by hexagon id for the hover
hexes = fig.data[0]
count_cells = ff.create_hexbin_map(df, lat=LAT, lon=LON, nx_hexagon=HEX_COLUMNS, min_count=1).data[0]
sum_cells = ff.create_hexbin_map(
    df, lat=LAT, lon=LON, color=FARE, agg_func=np.sum, nx_hexagon=HEX_COLUMNS, min_count=1
).data[0]
cell_stats = pd.DataFrame(
    {
        "count": pd.Series(count_cells.z, index=count_cells.locations),
        "sum": pd.Series(sum_cells.z, index=sum_cells.locations),
    }
).reindex(hexes.locations)
hexes.customdata = cell_stats.to_numpy()
hexes.hovertemplate = (
    "Trips: %{customdata[0]:,}<br>Mean fare: $%{z:,.0f}<br>Total fare: $%{customdata[1]:,.0f}<extra></extra>"
)
fig.update_traces(marker_line_width=1.5, marker_line_color=HEX_BORDER)

# Title with length-aware font scaling
title = "NYC Taxi Fares · hexbin-map-geographic · python · plotly · anyplot.ai"
n_chars = len(title)
title_fontsize = max(11, round(16 * 67 / n_chars)) if n_chars > 67 else 16

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    coloraxis_colorbar={
        "title": {"text": f"Avg {FARE} ($)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickprefix": "$",
        "tickformat": ",.0f",
        "len": 0.7,
        "thickness": 20,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin=margin,
    annotations=[
        {
            "text": TILE_CREDIT,
            "xref": "paper",
            "yref": "paper",
            "x": 0.005,
            "y": 0.01,
            "xanchor": "left",
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 10, "color": INK},
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
            "borderpad": 3,
        }
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
