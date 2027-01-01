"""anyplot.ai
flowmap-origin-destination: Origin-Destination Flow Map
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-20
"""

import math
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the ports, position 3 for the arcs
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
PORT_COLOR = IMPRINT_PALETTE[0]
ARC_COLOR = IMPRINT_PALETTE[2]
ARC_RGB = ", ".join(str(int(ARC_COLOR[i : i + 2], 16)) for i in (1, 3, 5))

# Basemap colors (theme-adaptive)
if THEME == "light":
    LAND_COLOR = "rgb(235, 232, 220)"
    OCEAN_COLOR = "rgb(215, 230, 245)"
    COAST_COLOR = "rgb(180, 175, 165)"
    COUNTRY_COLOR = "rgb(200, 195, 185)"
else:
    LAND_COLOR = "rgb(55, 55, 50)"
    OCEAN_COLOR = "rgb(28, 42, 60)"
    COAST_COLOR = "rgb(90, 88, 80)"
    COUNTRY_COLOR = "rgb(75, 73, 65)"

# Constants
OPACITY_MIN, OPACITY_MAX = 0.4, 0.7  # arc opacity for the smallest and the largest flow
WIDTH_MIN, WIDTH_MAX = 2, 10  # arc width in px for the smallest and the largest flow
LAT_RANGE = (-57, 82)  # latitudes shown; the full longitude range is always shown

# Columns: set these to your table's column names
ORIGIN = "Origin port"  # role: origin_name
DEST = "Destination port"  # role: dest_name
ORIGIN_LAT = "Origin latitude"  # role: origin_lat
ORIGIN_LON = "Origin longitude"  # role: origin_lon
DEST_LAT = "Destination latitude"  # role: dest_lat
DEST_LON = "Destination longitude"  # role: dest_lon
FLOW = "Trade volume (million tons)"  # role: flow

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
ports = {
    "Shanghai": (31.2, 121.5),
    "Los Angeles": (34.1, -118.2),
    "Rotterdam": (51.9, 4.5),
    "Singapore": (1.3, 103.8),
    "Dubai": (25.3, 55.3),
    "New York": (40.7, -74.0),
    "Tokyo": (35.7, 139.7),
    "Hamburg": (53.6, 10.0),
    "Busan": (35.2, 129.1),
    "Hong Kong": (22.3, 114.2),
    "Santos": (-23.9, -46.3),
    "Mumbai": (19.1, 72.9),
    "Sydney": (-33.9, 151.2),
    "Cape Town": (-33.9, 18.4),
    "Panama City": (9.0, -79.5),
}
routes = [
    ("Shanghai", "Los Angeles", 85),
    ("Shanghai", "Rotterdam", 72),
    ("Singapore", "Rotterdam", 68),
    ("Shanghai", "New York", 58),
    ("Hong Kong", "Los Angeles", 52),
    ("Tokyo", "Shanghai", 48),
    ("Rotterdam", "New York", 45),
    ("Dubai", "Rotterdam", 42),
    ("Busan", "Los Angeles", 40),
    ("Shanghai", "Hamburg", 38),
    ("Mumbai", "Singapore", 35),
    ("Shanghai", "Sydney", 32),
    ("Hong Kong", "Dubai", 30),
    ("Santos", "Rotterdam", 28),
    ("Cape Town", "Singapore", 25),
    ("Shanghai", "Dubai", 45),
    ("Singapore", "Hong Kong", 55),
    ("Los Angeles", "Panama City", 22),
    ("Rotterdam", "Mumbai", 20),
    ("Tokyo", "Los Angeles", 36),
    ("Sydney", "Singapore", 18),
    ("Hamburg", "New York", 24),
    ("Dubai", "Mumbai", 33),
    ("Busan", "Shanghai", 29),
    ("Hong Kong", "Hamburg", 26),
]
df = pd.DataFrame(
    {
        ORIGIN: [o for o, _, _ in routes],
        DEST: [d for _, d, _ in routes],
        ORIGIN_LAT: [ports[o][0] for o, _, _ in routes],
        ORIGIN_LON: [ports[o][1] for o, _, _ in routes],
        DEST_LAT: [ports[d][0] for _, d, _ in routes],
        DEST_LON: [ports[d][1] for _, d, _ in routes],
        FLOW: [v for _, _, v in routes],
    }
)

# Plot: reads only df and the constants above
min_flow, max_flow = df[FLOW].min(), df[FLOW].max()
flow_span = (max_flow - min_flow) or 1

fig = go.Figure()

t = np.linspace(0, 1, 50)
for _, row in df.iterrows():
    o_lat, o_lon = row[ORIGIN_LAT], row[ORIGIN_LON]
    d_lat, d_lon = row[DEST_LAT], row[DEST_LON]
    volume = row[FLOW]

    # Quadratic Bezier arc bent to one side of the straight line
    dist = math.hypot(d_lat - o_lat, d_lon - o_lon)
    ctrl_lat = (o_lat + d_lat) / 2 + (d_lon - o_lon) / (dist + 0.001) * dist * 0.4
    ctrl_lon = (o_lon + d_lon) / 2 - (d_lat - o_lat) / (dist + 0.001) * dist * 0.4

    arc_lats = (1 - t) ** 2 * o_lat + 2 * (1 - t) * t * ctrl_lat + t**2 * d_lat
    arc_lons = (1 - t) ** 2 * o_lon + 2 * (1 - t) * t * ctrl_lon + t**2 * d_lon

    share = (volume - min_flow) / flow_span
    width = WIDTH_MIN + (WIDTH_MAX - WIDTH_MIN) * share
    color = f"rgba({ARC_RGB}, {OPACITY_MIN + (OPACITY_MAX - OPACITY_MIN) * share:.2f})"

    fig.add_trace(
        go.Scattergeo(
            lon=arc_lons,
            lat=arc_lats,
            mode="lines",
            line={"width": width, "color": color},
            hovertemplate=f"{row[ORIGIN]} → {row[DEST]}<br>Volume: {volume:g} million tons<extra></extra>",
            showlegend=False,
        )
    )

    # Directional arrowhead at 85% along the arc, rotated to the Bezier tangent
    t_a = 0.85
    a_lat = (1 - t_a) ** 2 * o_lat + 2 * (1 - t_a) * t_a * ctrl_lat + t_a**2 * d_lat
    a_lon = (1 - t_a) ** 2 * o_lon + 2 * (1 - t_a) * t_a * ctrl_lon + t_a**2 * d_lon
    dir_lat = 2 * (1 - t_a) * (ctrl_lat - o_lat) + 2 * t_a * (d_lat - ctrl_lat)
    dir_lon = 2 * (1 - t_a) * (ctrl_lon - o_lon) + 2 * t_a * (d_lon - ctrl_lon)
    fig.add_trace(
        go.Scattergeo(
            lon=[a_lon],
            lat=[a_lat],
            mode="markers",
            marker={
                "symbol": "arrow",
                "size": max(6, int(width * 1.5)),
                "color": color,
                "angle": 90 - math.degrees(math.atan2(dir_lat, dir_lon)),
            },
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Port nodes: one row per port, flows summed over both ends
ends = pd.concat(
    [
        df[[ORIGIN, ORIGIN_LAT, ORIGIN_LON, FLOW]].set_axis(["port", "lat", "lon", "flow"], axis=1),
        df[[DEST, DEST_LAT, DEST_LON, FLOW]].set_axis(["port", "lat", "lon", "flow"], axis=1),
    ]
)
nodes = ends.groupby("port", sort=False).agg(lat=("lat", "first"), lon=("lon", "first"), total=("flow", "sum"))

# Label side per port, so each name stands beside its own dot and clear of the arcs
LABEL_POSITIONS = {
    "Shanghai": "middle left",
    "Tokyo": "middle right",
    "Busan": "top center",
    "Hong Kong": "bottom right",
    "Singapore": "bottom right",
    "Rotterdam": "top left",
    "Hamburg": "top right",
    "New York": "top left",
    "Los Angeles": "middle left",
    "Dubai": "top center",
    "Mumbai": "top right",
    "Santos": "middle left",
    "Cape Town": "bottom left",
    "Sydney": "bottom right",
    "Panama City": "middle left",
}

fig.add_trace(
    go.Scattergeo(
        lon=nodes["lon"],
        lat=nodes["lat"],
        mode="markers+text",
        marker={
            "size": 10 + 15 * nodes["total"] / nodes["total"].max(),
            "color": PORT_COLOR,
            "line": {"width": 2, "color": PAGE_BG},
        },
        text=nodes.index,
        textposition=[LABEL_POSITIONS.get(p, "top right") for p in nodes.index],
        textfont={"size": 11, "color": INK},
        customdata=nodes["total"],
        hovertemplate="%{text}<br>Total: %{customdata:g} million tons<extra></extra>",
        showlegend=False,
    )
)

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "flowmap-origin-destination · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.985,
        "yanchor": "top",
    },
    geo={
        "projection": {"type": "natural earth", "scale": 1},
        "lataxis": {"range": list(LAT_RANGE)},
        "domain": {"x": [0, 1], "y": [0, 1]},
        "showframe": True,
        "framecolor": COAST_COLOR,
        "showland": True,
        "landcolor": LAND_COLOR,
        "showocean": True,
        "oceancolor": OCEAN_COLOR,
        "showcoastlines": True,
        "coastlinecolor": COAST_COLOR,
        "coastlinewidth": 1,
        "showlakes": True,
        "lakecolor": OCEAN_COLOR,
        "showcountries": True,
        "countrycolor": COUNTRY_COLOR,
        "countrywidth": 0.5,
        "bgcolor": "rgba(0,0,0,0)",
    },
    paper_bgcolor=PAGE_BG,
    margin={"l": 5, "r": 5, "t": 45, "b": 43},
    annotations=[
        {
            "text": (
                "Illustrative volumes, not published statistics. "
                f"Arc width: trade volume, {min_flow:g} to {max_flow:g} million tons. "
                "Dot size: total of the port."
            ),
            "x": 0.5,
            "y": -0.03,
            "xref": "paper",
            "yref": "paper",
            "xanchor": "center",
            "yanchor": "top",
            "showarrow": False,
            "font": {"size": 12, "color": INK_SOFT},
        }
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
