"""anyplot.ai
map-connection-lines: Connection Lines Map (Origin-Destination)
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os

import plotly.graph_objects as go
from plotly.colors import sample_colorscale


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette position 4 (ochre) for the airport markers; imprint_seq marks ramp for the routes
AIRPORT_COLOR = "#BD8233"
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Data: major global flight routes between airports (lat, lon, city)
airports = {
    "JFK": (40.6413, -73.7781, "New York"),
    "LAX": (33.9416, -118.4085, "Los Angeles"),
    "LHR": (51.4700, -0.4543, "London"),
    "CDG": (49.0097, 2.5479, "Paris"),
    "NRT": (35.7720, 140.3929, "Tokyo"),
    "SYD": (-33.9399, 151.1753, "Sydney"),
    "DXB": (25.2532, 55.3657, "Dubai"),
    "SIN": (1.3644, 103.9915, "Singapore"),
    "HKG": (22.3080, 113.9185, "Hong Kong"),
    "FRA": (50.0379, 8.5622, "Frankfurt"),
}

# (origin, destination, passengers in thousands per year)
routes = [
    ("JFK", "LHR", 4200),
    ("JFK", "CDG", 2800),
    ("LAX", "NRT", 3100),
    ("LAX", "SYD", 1900),
    ("LHR", "DXB", 3500),
    ("LHR", "SIN", 2200),
    ("LHR", "HKG", 2900),
    ("CDG", "NRT", 1800),
    ("DXB", "SIN", 2600),
    ("DXB", "HKG", 2100),
    ("SIN", "SYD", 2400),
    ("HKG", "NRT", 2700),
    ("FRA", "JFK", 3000),
    ("FRA", "DXB", 2300),
    ("SIN", "NRT", 1600),
]

min_pass = min(r[2] for r in routes)
max_pass = max(r[2] for r in routes)

# Map geographic colors (theme-adaptive)
if THEME == "light":
    land_color = "#EAE8E1"
    ocean_color = "#D5E5EE"
    coast_color = "#9A9A92"
    country_color = "#C2C0BA"
else:
    land_color = "#252521"
    ocean_color = "#1C2330"
    coast_color = "#4A4A44"
    country_color = "#383835"


def route_style(passengers):
    """Color, width and opacity of a route: volume runs along the ramp, opacity falls from 1 to 0.6."""
    t = (passengers - min_pass) / (max_pass - min_pass)
    return sample_colorscale(SEQ_MARKS, t)[0], 2 + t * 7, 1.0 - t * 0.4


# Plot
fig = go.Figure()

# Flight routes: color, width and opacity all encode passenger volume
for origin, dest, passengers in routes:
    origin_lat, origin_lon, origin_city = airports[origin]
    dest_lat, dest_lon, dest_city = airports[dest]
    color, width, opacity = route_style(passengers)
    fig.add_trace(
        go.Scattergeo(
            lon=[origin_lon, dest_lon],
            lat=[origin_lat, dest_lat],
            mode="lines",
            line={"width": width, "color": color},
            opacity=opacity,
            hovertemplate=f"{origin_city} → {dest_city}<br>{passengers:,}K passengers/year<extra></extra>",
            showlegend=False,
        )
    )

# Legend: three representative passenger volumes drawn in the route style
for leg_label, leg_pass in [("Low (1.6M/yr)", 1600), ("Medium (2.9M/yr)", 2900), ("High (4.2M/yr)", 4200)]:
    color, width, opacity = route_style(leg_pass)
    fig.add_trace(
        go.Scattergeo(
            lon=[None],
            lat=[None],
            mode="lines",
            line={"width": width, "color": color},
            opacity=opacity,
            name=leg_label,
            showlegend=True,
        )
    )

# Airport codes: most sit beside their marker; the three crowded European hubs get
# their label out in open water or land on a thin leader line, the marker stays at its true coordinates
text_positions = {
    "JFK": "bottom right",
    "LAX": "bottom left",
    "SYD": "bottom center",
    "SIN": "bottom left",
    "NRT": "middle right",
}
label_anchor = {"LHR": (60.0, -17.0), "CDG": (38.0, -10.0), "FRA": (60.0, 20.0)}
label_position = {"LHR": "middle left", "CDG": "middle left", "FRA": "middle right"}

airport_codes = list(airports.keys())
for code in label_anchor:
    lat, lon, _ = airports[code]
    anchor_lat, anchor_lon = label_anchor[code]
    fig.add_trace(
        go.Scattergeo(
            lon=[lon, anchor_lon],
            lat=[lat, anchor_lat],
            mode="lines+text",
            line={"width": 1, "color": INK_SOFT},
            text=["", code],
            textposition=label_position[code],
            textfont={"size": 10, "color": INK, "family": "Arial"},
            hoverinfo="skip",
            showlegend=False,
        )
    )

fig.add_trace(
    go.Scattergeo(
        lon=[airports[c][1] for c in airport_codes],
        lat=[airports[c][0] for c in airport_codes],
        mode="markers+text",
        marker={"size": 8, "color": AIRPORT_COLOR, "line": {"width": 1, "color": INK}},
        text=[c if c not in label_anchor else "" for c in airport_codes],
        textposition=[text_positions.get(c, "top center") for c in airport_codes],
        textfont={"size": 10, "color": INK, "family": "Arial"},
        hovertemplate="%{customdata}<extra></extra>",
        customdata=[f"{airports[c][2]} ({c})" for c in airport_codes],
        name="Airports",
        showlegend=True,
    )
)

# Title with auto-scaled fontsize (baseline 67 chars → 16px)
title = "Global Flight Routes · map-connection-lines · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    geo={
        "projection_type": "natural earth",
        "showland": True,
        "landcolor": land_color,
        "showocean": True,
        "oceancolor": ocean_color,
        "showcoastlines": True,
        "coastlinecolor": coast_color,
        "coastlinewidth": 0.8,
        "showlakes": True,
        "lakecolor": ocean_color,
        "showcountries": True,
        "countrycolor": country_color,
        "countrywidth": 0.4,
        "showframe": False,
        "lataxis": {"range": [-90, 90]},
        "lonaxis": {"range": [-180, 180]},
        "bgcolor": PAGE_BG,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 10},
        "title": {"text": "Passenger volume", "font": {"size": 10, "color": INK_SOFT}},
        "x": 0.01,
        "y": 0.01,
        "xanchor": "left",
        "yanchor": "bottom",
    },
    margin={"l": 20, "r": 20, "t": 70, "b": 20},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
