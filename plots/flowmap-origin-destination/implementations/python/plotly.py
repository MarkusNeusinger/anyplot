"""anyplot.ai
flowmap-origin-destination: Origin-Destination Flow Map
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-20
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the airports, position 3 for the flow arcs
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
NODE_COLOR = IMPRINT_PALETTE[0]
ARC_COLOR = IMPRINT_PALETTE[2]
ARC_RGB = ", ".join(str(int(ARC_COLOR[i : i + 2], 16)) for i in (1, 3, 5))

# Basemap colors (theme-adaptive, quieter than the arcs)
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

# Column constants
ORIGIN_NAME = "Origin airport"  # role: origin_name
DEST_NAME = "Destination airport"  # role: dest_name
ORIGIN_LAT = "Origin latitude (°)"  # role: origin_lat
ORIGIN_LON = "Origin longitude (°)"  # role: origin_lon
DEST_LAT = "Destination latitude (°)"  # role: dest_lat
DEST_LON = "Destination longitude (°)"  # role: dest_lon
FLOW = "Passengers (millions per year)"  # role: flow

# Data: passenger traffic between major hub airports (illustrative volumes, example table)
airports = {
    "London": (51.47, -0.45),
    "New York": (40.64, -73.78),
    "Dubai": (25.25, 55.37),
    "Singapore": (1.36, 103.99),
    "Hong Kong": (22.31, 113.91),
    "Tokyo": (35.55, 139.78),
    "Los Angeles": (33.94, -118.41),
    "Frankfurt": (50.04, 8.56),
    "Sydney": (-33.94, 151.18),
    "Johannesburg": (-26.14, 28.25),
    "São Paulo": (-23.43, -46.47),
    "Delhi": (28.56, 77.10),
    "Bangkok": (13.69, 100.75),
    "Toronto": (43.68, -79.63),
    "Istanbul": (41.26, 28.74),
}
routes = [
    ("London", "New York", 3.9),
    ("New York", "London", 3.7),
    ("London", "Dubai", 2.9),
    ("Dubai", "London", 2.8),
    ("Dubai", "Delhi", 2.6),
    ("Delhi", "Dubai", 2.5),
    ("Singapore", "Hong Kong", 2.2),
    ("Hong Kong", "Singapore", 2.1),
    ("Hong Kong", "Tokyo", 1.9),
    ("Singapore", "Sydney", 1.8),
    ("Sydney", "Singapore", 1.7),
    ("Frankfurt", "New York", 2.4),
    ("Los Angeles", "New York", 3.1),
    ("New York", "Los Angeles", 3.0),
    ("Toronto", "London", 1.6),
    ("Istanbul", "Frankfurt", 1.5),
    ("Istanbul", "Dubai", 1.2),
    ("Bangkok", "Hong Kong", 1.7),
    ("Bangkok", "Singapore", 1.4),
    ("Johannesburg", "Dubai", 0.9),
    ("Johannesburg", "London", 1.1),
    ("São Paulo", "London", 0.8),
    ("São Paulo", "New York", 1.3),
    ("Toronto", "Los Angeles", 1.0),
    ("Delhi", "Singapore", 1.1),
    ("Tokyo", "Singapore", 1.3),
]
df = pd.DataFrame(
    {
        ORIGIN_NAME: [o for o, _, _ in routes],
        DEST_NAME: [d for _, d, _ in routes],
        ORIGIN_LAT: [airports[o][0] for o, _, _ in routes],
        ORIGIN_LON: [airports[o][1] for o, _, _ in routes],
        DEST_LAT: [airports[d][0] for _, d, _ in routes],
        DEST_LON: [airports[d][1] for _, d, _ in routes],
        FLOW: [v for _, _, v in routes],
    }
)

# Plot
# Label placement per airport, chosen to stay clear of neighbours and arcs
label_positions = {
    "London": "top left",
    "New York": "bottom right",
    "Dubai": "top left",
    "Singapore": "bottom right",
    "Hong Kong": "top right",
    "Tokyo": "top right",
    "Los Angeles": "bottom left",
    "Frankfurt": "top right",
    "Sydney": "bottom right",
    "Johannesburg": "bottom center",
    "São Paulo": "bottom left",
    "Delhi": "top right",
    "Bangkok": "bottom left",
    "Toronto": "top left",
    "Istanbul": "top center",
}

flow_min, flow_max = df[FLOW].min(), df[FLOW].max()
intensity = (df[FLOW] - flow_min) / (flow_max - flow_min)
line_widths = 2 + 8 * intensity
opacities = 0.35 + 0.40 * intensity
t = np.linspace(0, 1, 50)
t_arrow = 0.85

fig = go.Figure()

for i, row in df.iterrows():
    o_lat, o_lon = row[ORIGIN_LAT], row[ORIGIN_LON]
    d_lat, d_lon = row[DEST_LAT], row[DEST_LON]

    # Quadratic Bezier arc: control point pushed sideways from the midpoint, sign by direction
    dist = np.hypot(d_lat - o_lat, d_lon - o_lon)
    bend = dist * 0.4 / (dist + 0.001)
    ctrl_lat = (o_lat + d_lat) / 2 + (d_lon - o_lon) * bend
    ctrl_lon = (o_lon + d_lon) / 2 - (d_lat - o_lat) * bend

    arc_lats = (1 - t) ** 2 * o_lat + 2 * (1 - t) * t * ctrl_lat + t**2 * d_lat
    arc_lons = (1 - t) ** 2 * o_lon + 2 * (1 - t) * t * ctrl_lon + t**2 * d_lon
    color = f"rgba({ARC_RGB}, {opacities[i]:.2f})"

    fig.add_trace(
        go.Scattergeo(
            lon=arc_lons,
            lat=arc_lats,
            mode="lines",
            line={"width": line_widths[i], "color": color},
            hoverinfo="text",
            hovertext=f"{row[ORIGIN_NAME]} → {row[DEST_NAME]}<br>{FLOW}: {row[FLOW]}",
            showlegend=False,
        )
    )

    # Direction arrow near the destination, rotated to the Bezier tangent
    a_lat = (1 - t_arrow) ** 2 * o_lat + 2 * (1 - t_arrow) * t_arrow * ctrl_lat + t_arrow**2 * d_lat
    a_lon = (1 - t_arrow) ** 2 * o_lon + 2 * (1 - t_arrow) * t_arrow * ctrl_lon + t_arrow**2 * d_lon
    dir_lat = 2 * (1 - t_arrow) * (ctrl_lat - o_lat) + 2 * t_arrow * (d_lat - ctrl_lat)
    dir_lon = 2 * (1 - t_arrow) * (ctrl_lon - o_lon) + 2 * t_arrow * (d_lon - ctrl_lon)
    fig.add_trace(
        go.Scattergeo(
            lon=[a_lon],
            lat=[a_lat],
            mode="markers",
            marker={
                "symbol": "arrow",
                "size": max(6, int(line_widths[i] * 1.5)),
                "color": color,
                "angle": 90 - np.degrees(np.arctan2(dir_lat, dir_lon)),
            },
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Airport nodes sized by total traffic (departures + arrivals)
totals = (
    df.groupby(ORIGIN_NAME, sort=False)[FLOW].sum().add(df.groupby(DEST_NAME, sort=False)[FLOW].sum(), fill_value=0)
)
node_lat = pd.concat([df.set_index(ORIGIN_NAME)[ORIGIN_LAT], df.set_index(DEST_NAME)[DEST_LAT]])
node_lon = pd.concat([df.set_index(ORIGIN_NAME)[ORIGIN_LON], df.set_index(DEST_NAME)[DEST_LON]])
node_lat = node_lat[~node_lat.index.duplicated()].loc[totals.index]
node_lon = node_lon[~node_lon.index.duplicated()].loc[totals.index]

fig.add_trace(
    go.Scattergeo(
        lon=node_lon,
        lat=node_lat,
        mode="markers+text",
        marker={"size": 10 + 15 * totals / totals.max(), "color": NODE_COLOR, "line": {"width": 2, "color": PAGE_BG}},
        text=totals.index,
        textposition=[label_positions.get(name, "top center") for name in totals.index],
        textfont={"size": 11, "color": INK_SOFT},
        hoverinfo="text",
        hovertext=[f"{name}<br>Total: {total:.1f} million passengers" for name, total in totals.items()],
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
    },
    geo={
        "projection_type": "natural earth",
        "lataxis_range": [-58, 85],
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
    margin={"l": 20, "r": 20, "t": 50, "b": 40},
    annotations=[
        {
            "text": f"Arc width proportional to annual passengers ({FLOW.split('(')[1].split(' per')[0]}); arrows point to the destination",
            "x": 0.5,
            "y": 0,
            "yshift": -8,
            "xref": "paper",
            "yref": "paper",
            "yanchor": "top",
            "showarrow": False,
            "font": {"size": 12, "color": INK_MUTED},
        }
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
