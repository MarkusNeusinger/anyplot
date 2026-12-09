"""anyplot.ai
scatter-map-geographic: Scatter Map with Geographic Points
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-18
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
LAND_COLOR = "#E5E5E5" if THEME == "light" else "#3A3A36"
OCEAN_COLOR = "#D4E8F2" if THEME == "light" else "#2A3F4D"
COAST_COLOR = "#999999" if THEME == "light" else "#666666"
COUNTRY_COLOR = "#CCCCCC" if THEME == "light" else "#555555"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored points sit on the land fill, not on the page)
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
SIZE_MIN, SIZE_MAX = 6, 22  # marker diameter in px for the fewest and the most readings

# Columns: set these to your table's column names
SENSOR = "Sensor city"  # role: label
LATITUDE = "Latitude (°)"  # role: latitude
LONGITUDE = "Longitude (°)"  # role: longitude
AQI = "AQI"  # role: value
READINGS = "Readings per month"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("sensors.csv")
rng = np.random.default_rng(42)
# (city, latitude, longitude, typical AQI of its region)
sensors = [
    ("New York", 40.7, -74.0, 70),
    ("Boston", 42.4, -71.1, 55),
    ("Philadelphia", 39.95, -75.2, 70),
    ("Washington", 38.9, -77.0, 60),
    ("Pittsburgh", 40.4, -80.0, 75),
    ("Chicago", 41.9, -87.6, 70),
    ("Detroit", 42.3, -83.0, 70),
    ("Atlanta", 33.7, -84.4, 65),
    ("Miami", 25.8, -80.2, 50),
    ("Houston", 29.8, -95.4, 80),
    ("Dallas", 32.8, -96.8, 70),
    ("Denver", 39.7, -105.0, 55),
    ("Los Angeles", 34.05, -118.2, 95),
    ("San Francisco", 37.8, -122.4, 60),
    ("Seattle", 47.6, -122.3, 45),
    ("Toronto", 43.65, -79.4, 55),
    ("Mexico City", 19.4, -99.1, 110),
    ("London", 51.5, -0.1, 60),
    ("Paris", 48.9, 2.35, 70),
    ("Berlin", 52.5, 13.4, 60),
    ("Madrid", 40.4, -3.7, 65),
    ("Rome", 41.9, 12.5, 75),
    ("Warsaw", 52.2, 21.0, 95),
    ("Vienna", 48.2, 16.4, 60),
    ("Milan", 45.5, 9.2, 100),
    ("Istanbul", 41.0, 29.0, 90),
    ("Stockholm", 59.3, 18.1, 40),
    ("Kyiv", 50.45, 30.5, 85),
    ("Athens", 38.0, 23.7, 80),
    ("Beijing", 39.9, 116.4, 150),
    ("Shanghai", 31.2, 121.5, 110),
    ("Chengdu", 30.7, 104.1, 125),
    ("Guangzhou", 23.1, 113.3, 100),
    ("Delhi", 28.6, 77.2, 210),
    ("Mumbai", 19.1, 72.9, 130),
    ("Kolkata", 22.6, 88.4, 150),
    ("Dhaka", 23.8, 90.4, 190),
    ("Karachi", 24.9, 67.0, 160),
    ("Lahore", 31.5, 74.3, 200),
    ("Bangkok", 13.75, 100.5, 110),
    ("Hanoi", 21.0, 105.85, 130),
    ("Jakarta", -6.2, 106.8, 140),
    ("Manila", 14.6, 121.0, 80),
    ("Seoul", 37.6, 127.0, 90),
    ("Tokyo", 35.7, 139.7, 60),
    ("Tehran", 35.7, 51.4, 130),
    ("Singapore", 1.35, 103.8, 55),
    ("Ho Chi Minh City", 10.8, 106.7, 100),
    ("Riyadh", 24.7, 46.7, 120),
    ("Cairo", 30.0, 31.2, 140),
    ("Lagos", 6.5, 3.4, 130),
    ("Nairobi", -1.3, 36.8, 70),
    ("Johannesburg", -26.2, 28.0, 85),
    ("Cape Town", -33.9, 18.4, 45),
    ("Addis Ababa", 9.0, 38.75, 95),
    ("Kinshasa", -4.3, 15.3, 100),
    ("Accra", 5.6, -0.2, 90),
    ("Casablanca", 33.6, -7.6, 65),
    ("Dakar", 14.7, -17.4, 80),
    ("São Paulo", -23.55, -46.6, 75),
    ("Buenos Aires", -34.6, -58.4, 50),
    ("Lima", -12.05, -77.0, 90),
    ("Bogotá", 4.7, -74.1, 70),
    ("Santiago", -33.45, -70.65, 85),
    ("Rio de Janeiro", -22.9, -43.2, 65),
    ("Sydney", -33.9, 151.2, 35),
    ("Melbourne", -37.8, 145.0, 35),
    ("Perth", -31.95, 115.9, 30),
    ("Auckland", -36.85, 174.75, 25),
    ("Brisbane", -27.5, 153.0, 35),
]
df = pd.DataFrame(
    {
        SENSOR: [s[0] for s in sensors],
        LATITUDE: [s[1] for s in sensors],
        LONGITUDE: [s[2] for s in sensors],
        AQI: [round(s[3] * rng.uniform(0.7, 1.4)) for s in sensors],
        READINGS: rng.integers(8, 31, len(sensors)),
    }
)

# Plot: reads only df and the constants above
readings_min, readings_max = df[READINGS].min(), df[READINGS].max()


def marker_size(readings):
    """Marker diameter in px: linear in the readings, SIZE_MIN to SIZE_MAX."""
    span = max(readings_max - readings_min, 1)
    return SIZE_MIN + (readings - readings_min) / span * (SIZE_MAX - SIZE_MIN)


fig = go.Figure()
fig.add_trace(
    go.Scattergeo(
        lat=df[LATITUDE],
        lon=df[LONGITUDE],
        mode="markers",
        showlegend=False,
        marker={
            "size": marker_size(df[READINGS]),
            "color": df[AQI],
            "colorscale": SEQ_MARKS,
            "opacity": 1,
            "line": {"width": 0.8, "color": INK},
            "colorbar": {
                "title": {"text": AQI, "font": {"size": 13, "color": INK}},
                "tickfont": {"size": 11, "color": INK_SOFT},
                "len": 0.7,
                "thickness": 14,
                "x": 0.99,
                "outlinewidth": 0,
            },
        },
        customdata=np.column_stack([df[SENSOR], df[AQI], df[READINGS]]),
        hovertemplate="<b>%{customdata[0]}</b><br>Lat: %{lat:.2f}°<br>Lon: %{lon:.2f}°"
        f"<br>{AQI}: %{{customdata[1]}}<br>{READINGS}: %{{customdata[2]}}<extra></extra>",
    )
)

# Size legend: reference markers at the fewest, a middle and the most readings, same size mapping
for ref in np.unique(np.round(np.linspace(readings_min, readings_max, 3))):
    fig.add_trace(
        go.Scattergeo(
            lat=[None],
            lon=[None],
            mode="markers",
            name=f"{int(ref)}",
            marker={"size": marker_size(ref), "color": LAND_COLOR, "line": {"width": 1, "color": INK}},
        )
    )

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "scatter-map-geographic · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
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
        "coastlinewidth": 0.6,
        "showcountries": True,
        "countrycolor": COUNTRY_COLOR,
        "countrywidth": 0.4,
        "showlakes": True,
        "lakecolor": OCEAN_COLOR,
        "bgcolor": PAGE_BG,
        "framecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 10, "r": 10, "t": 50, "b": 10},
    font={"color": INK},
    legend={
        "title": {"text": READINGS, "font": {"size": 12, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.1,
        "xanchor": "left",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
)

# Save as PNG and HTML
script_dir = os.path.dirname(os.path.abspath(__file__))
fig.write_image(os.path.join(script_dir, f"plot-{THEME}.png"), width=800, height=450, scale=4)
fig.write_html(os.path.join(script_dir, f"plot-{THEME}.html"), include_plotlyjs="cdn")
