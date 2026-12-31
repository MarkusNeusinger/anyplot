""" anyplot.ai
map-tile-background: Map with Tile Background
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-31
"""

import os
import sys


# Remove this script's directory from sys.path so "plotly.py" doesn't shadow
# the installed plotly package when Python prepends the script dir.
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _script_dir]

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: brand green first
BRAND = "#009E73"

# Imprint sequential ramp for colored marks, per theme
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# USGS The National Map topo tiles (public, keyless); row before column in the template
TILES = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"

# Columns: set these to your table's column names
TRAILHEAD = "Trailhead"  # role: label
LAT = "Latitude"  # role: lat
LON = "Longitude"  # role: lon
HIKERS = "Annual hikers (thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("trailheads.csv")
df = pd.DataFrame(
    {
        TRAILHEAD: [
            "Angels Landing",
            "Half Dome",
            "Bright Angel",
            "Delicate Arch",
            "Cascade Pass",
            "Mount Whitney",
            "Grinnell Glacier",
            "Skyline Trail",
            "Hoh River",
            "Mount Washburn",
            "Bear Lake",
            "Cleetwood Cove",
            "Jenny Lake",
        ],
        LAT: [
            37.2590,
            37.7326,
            36.0576,
            38.7436,
            48.4730,
            36.5786,
            48.7966,
            46.7860,
            47.8602,
            44.7920,
            40.3126,
            42.9690,
            43.7513,
        ],
        LON: [
            -112.9511,
            -119.5577,
            -112.1401,
            -109.4993,
            -121.0750,
            -118.2292,
            -113.7180,
            -121.7350,
            -123.9350,
            -110.4330,
            -105.6450,
            -122.0070,
            -110.7242,
        ],
        HIKERS: [250, 50, 650, 450, 30, 100, 120, 380, 90, 200, 550, 150, 480],
    }
)

# Plot: reads only df and the constants above
# View fitted to the data bounds: pick the zoom at which both spans fit the map area
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 20, "r": 100, "t": 78, "b": 20}
MAP_W, MAP_H = WIDTH - MARGIN["l"] - MARGIN["r"], HEIGHT - MARGIN["t"] - MARGIN["b"]
PAD = 1.25


def mercator_y(lat):
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))


lon_span = df[LON].max() - df[LON].min()
merc_span = mercator_y(df[LAT].max()) - mercator_y(df[LAT].min())
zoom = min(np.log2(360 * MAP_W / (512 * lon_span * PAD)), np.log2(360 * MAP_H / (512 * merc_span * PAD)))
center = {"lat": float((df[LAT].max() + df[LAT].min()) / 2), "lon": float((df[LON].max() + df[LON].min()) / 2)}

# Pixel position of each point inside the map area (origin top left), to place labels beside the circles
world_px = 512 * 2**zoom
px = MAP_W / 2 + (df[LON] - center["lon"]) / 360 * world_px
py = MAP_H / 2 - (mercator_y(df[LAT]) - mercator_y(center["lat"])) / 360 * world_px

# Marker diameters (12-28 px) scale with the visitor count
size = 12 + (df[HIKERS] - df[HIKERS].min()) / (df[HIKERS].max() - df[HIKERS].min()) * 16

# Each label goes on the first side (right, left, above, below) where its box clears every circle
# and every label placed before it; the largest circles choose first
GAP, FONT, LABEL_H = 4, 12, 15
circles = [(px[i], py[i], size[i] / 2 + 2) for i in df.index]
placed = []
labels = {}
for i in df[HIKERS].sort_values(ascending=False).index:
    name = df.loc[i, TRAILHEAD]
    w = 6.3 * len(name)
    r = size[i] / 2 + 2 + GAP
    options = [
        ("left", px[i] + r, px[i] + r + w, py[i] - LABEL_H / 2, py[i] + LABEL_H / 2, r, 0),
        ("right", px[i] - r - w, px[i] - r, py[i] - LABEL_H / 2, py[i] + LABEL_H / 2, -r, 0),
        ("center", px[i] - w / 2, px[i] + w / 2, py[i] - r - LABEL_H, py[i] - r, 0, -r - LABEL_H / 2),
        ("center", px[i] - w / 2, px[i] + w / 2, py[i] + r, py[i] + r + LABEL_H, 0, r + LABEL_H / 2),
    ]
    fits = [
        o
        for o in options
        if all(not (o[1] < cx + cr and o[2] > cx - cr and o[3] < cy + cr and o[4] > cy - cr) for cx, cy, cr in circles)
        and all(not (o[1] < a1 and o[2] > a0 and o[3] < b1 and o[4] > b0) for a0, a1, b0, b1 in placed)
        and o[1] >= 0
        and o[2] <= MAP_W
        and o[3] >= 0
        and o[4] <= MAP_H
    ]
    anchor, x0, x1, y0, y1, dx, dy = (fits or options)[0]
    placed.append((x0, x1, y0, y1))
    labels[i] = (anchor, dx, dy)

fig = go.Figure()

# Halo in the page color keeps each marker separated from busy tiles
fig.add_trace(
    go.Scattermap(
        lat=df[LAT],
        lon=df[LON],
        mode="markers",
        marker={"size": size + 4, "color": PAGE_BG, "opacity": 0.9},
        hoverinfo="skip",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scattermap(
        lat=df[LAT],
        lon=df[LON],
        mode="markers",
        marker={
            "size": size,
            "color": df[HIKERS],
            "colorscale": SEQ_MARKS,
            "opacity": 0.92,
            "colorbar": {
                "title": {"text": HIKERS, "side": "right", "font": {"size": 12, "color": INK}},
                "tickfont": {"size": 11, "color": INK_SOFT},
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
                "thickness": 16,
                "len": 0.9,
                "x": 1.02,
                "xanchor": "left",
                "y": 0.5,
            },
        },
        customdata=df[TRAILHEAD],
        hovertemplate="<b>%{customdata}</b><br>" + HIKERS + ": %{marker.color:,.0f}<extra></extra>",
        showlegend=False,
    )
)

top = df.loc[df[HIKERS].idxmax()]
title = "Western US Trailheads by Annual Hikers · map-tile-background · python · plotly · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

# Labels are layout annotations (crisp text) anchored beside their circles; the credit, the busiest-trailhead
# callout and the caption sit on the page
label_notes = [
    {
        "text": df.loc[i, TRAILHEAD],
        "xref": "paper",
        "yref": "paper",
        "x": px[i] / MAP_W,
        "y": 1 - py[i] / MAP_H,
        "xanchor": anchor,
        "yanchor": "middle",
        "xshift": dx,
        "yshift": -dy,
        "showarrow": False,
        "font": {"size": FONT, "color": INK},
    }
    for i, (anchor, dx, dy) in labels.items()
]

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": title,
        "font": {"size": max(title_size, 12), "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
        "yanchor": "top",
    },
    map={
        "style": "white-bg",
        "center": center,
        "zoom": float(zoom),
        "layers": [
            {
                "sourcetype": "geojson",
                "source": {
                    "type": "Polygon",
                    "coordinates": [[[-180, -85], [180, -85], [180, 85], [-180, 85], [-180, -85]]],
                },
                "type": "fill",
                "color": PAGE_BG,
                "opacity": 1,
                "below": "traces",
            },
            {
                "sourcetype": "raster",
                "source": [TILES],
                "type": "raster",
                "opacity": 0.5 if THEME == "light" else 0.35,
                "below": "traces",
            },
        ],
    },
    margin=MARGIN,
    annotations=label_notes
    + [
        {
            "text": "Illustrative hiker numbers, not published statistics.",
            "xref": "paper",
            "yref": "paper",
            "x": 0.5,
            "y": 1,
            "yshift": 6,
            "xanchor": "center",
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 12, "color": INK_SOFT},
        },
        {
            "text": "Basemap: USGS The National Map",
            "xref": "paper",
            "yref": "paper",
            "x": 0.99,
            "y": 0.01,
            "xanchor": "right",
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 10, "color": INK_SOFT},
            "bgcolor": ELEVATED_BG,
        },
        {
            "text": f"<b>★ Busiest trailhead</b><br>{top[TRAILHEAD]} · {top[HIKERS]:,.0f}k hikers/yr",
            "xref": "paper",
            "yref": "paper",
            "x": 0.015,
            "y": 0.03,
            "xanchor": "left",
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 12, "color": INK},
            "bgcolor": ELEVATED_BG,
            "bordercolor": BRAND,
            "borderwidth": 2,
            "borderpad": 6,
            "align": "left",
        },
    ],
)

fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
