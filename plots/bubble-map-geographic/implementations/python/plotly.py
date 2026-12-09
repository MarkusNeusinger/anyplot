"""anyplot.ai
bubble-map-geographic: Bubble Map with Sized Geographic Markers
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-18
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

LAND_COLOR = "#E8E4D8" if THEME == "light" else "#2E2E28"
OCEAN_COLOR = "#D0E4F0" if THEME == "light" else "#1A2535"
COAST_COLOR = "#B0A890" if THEME == "light" else "#4A4A40"
COUNTRY_COLOR = "#C8C4B4" if THEME == "light" else "#3A3A34"

# Imprint palette: one color per region, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_DIAMETER = 38  # marker diameter in px of the largest bubble; area scales with the value
REGION_ORDER = ["Asia", "Europe", "North America", "South America", "Africa", "Oceania"]  # color order
FIG_W, FIG_H = 800, 450  # layout px; saved at scale 4 -> 3200 x 1800
MARGIN = {"l": 10, "r": 10, "t": 40, "b": 10}
REFERENCE_SHARES = [1.0, 0.5, 0.15]  # size-legend bubbles as shares of the largest value

# Columns: set these to your table's column names
CITY = "City"  # role: label
LAT = "Latitude"  # role: latitude
LON = "Longitude"  # role: longitude
POPULATION = "Population (millions)"  # role: value
REGION = "Region"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("cities.csv")
df = pd.DataFrame(
    [
        ("Tokyo", 35.6762, 139.6503, 37.4, "Asia"),
        ("Delhi", 28.7041, 77.1025, 31.2, "Asia"),
        ("Shanghai", 31.2304, 121.4737, 27.8, "Asia"),
        ("São Paulo", -23.5505, -46.6333, 22.4, "South America"),
        ("Mexico City", 19.4326, -99.1332, 21.9, "North America"),
        ("Cairo", 30.0444, 31.2357, 21.3, "Africa"),
        ("Mumbai", 19.0760, 72.8777, 20.7, "Asia"),
        ("Beijing", 39.9042, 116.4074, 20.5, "Asia"),
        ("Dhaka", 23.8103, 90.4125, 22.5, "Asia"),
        ("Osaka", 34.6937, 135.5023, 19.2, "Asia"),
        ("New York", 40.7128, -74.0060, 18.8, "North America"),
        ("Karachi", 24.8607, 67.0011, 16.5, "Asia"),
        ("Buenos Aires", -34.6037, -58.3816, 15.2, "South America"),
        ("Istanbul", 41.0082, 28.9784, 15.4, "Europe"),
        ("Lagos", 6.5244, 3.3792, 14.9, "Africa"),
        ("Manila", 14.5995, 120.9842, 14.4, "Asia"),
        ("Rio de Janeiro", -22.9068, -43.1729, 13.5, "South America"),
        ("Los Angeles", 34.0522, -118.2437, 12.5, "North America"),
        ("Moscow", 55.7558, 37.6173, 12.5, "Europe"),
        ("Paris", 48.8566, 2.3522, 11.1, "Europe"),
        ("London", 51.5074, -0.1278, 9.5, "Europe"),
        ("Lima", -12.0464, -77.0428, 10.9, "South America"),
        ("Bangkok", 13.7563, 100.5018, 10.7, "Asia"),
        ("Jakarta", -6.2088, 106.8456, 10.6, "Asia"),
        ("Seoul", 37.5665, 126.9780, 9.9, "Asia"),
        ("Sydney", -33.8688, 151.2093, 5.4, "Oceania"),
        ("Melbourne", -37.8136, 144.9631, 5.0, "Oceania"),
        ("Toronto", 43.6532, -79.3832, 6.3, "North America"),
        ("Chicago", 41.8781, -87.6298, 8.9, "North America"),
        ("Singapore", 1.3521, 103.8198, 5.9, "Asia"),
    ],
    columns=[CITY, LAT, LON, POPULATION, REGION],
)

# Plot
pop_max = df[POPULATION].max()
df["diameter"] = MAX_DIAMETER * (df[POPULATION] / pop_max) ** 0.5  # area proportional to the value

fig = go.Figure()

# Regions in canonical Imprint order; larger bubbles are drawn first so small ones stay on top
for i, region in enumerate(REGION_ORDER):
    rows = df[df[REGION] == region].sort_values(POPULATION, ascending=False)
    fig.add_trace(
        go.Scattergeo(
            lon=rows[LON],
            lat=rows[LAT],
            text=rows[CITY],
            customdata=rows[POPULATION],
            marker={
                "size": rows["diameter"],
                "color": IMPRINT_PALETTE[i],
                "opacity": 0.65,
                "line": {"width": 0.75, "color": PAGE_BG},
                "sizemode": "diameter",
            },
            name=str(region),
            legend="legend",
            hovertemplate="%{text}<br>Population: %{customdata:.1f}M<extra></extra>",
        )
    )

lat_pad, lon_pad = 20, 20
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={
        "text": "World City Populations · bubble-map-geographic · python · plotly · anyplot.ai",
        "font": {"size": 15, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    geo={
        "showland": True,
        "landcolor": LAND_COLOR,
        "showocean": True,
        "oceancolor": OCEAN_COLOR,
        "showlakes": False,
        "showcoastlines": True,
        "coastlinecolor": COAST_COLOR,
        "coastlinewidth": 0.5,
        "showframe": True,
        "framecolor": INK_SOFT,
        "framewidth": 0.5,
        "showcountries": True,
        "countrycolor": COUNTRY_COLOR,
        "countrywidth": 0.25,
        "projection_type": "natural earth",
        "lataxis": {"range": [max(-90, df[LAT].min() - lat_pad), min(90, df[LAT].max() + lat_pad)]},
        "lonaxis": {"range": [max(-180, df[LON].min() - lon_pad), min(180, df[LON].max() + lon_pad)]},
        "bgcolor": PAGE_BG,
    },
    legend={
        "title": {"text": "Region", "font": {"size": 11, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "itemsizing": "constant",
        "x": 0.015,
        "y": 0.03,
        "xanchor": "left",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 0.5,
    },
    width=FIG_W,
    height=FIG_H,
    margin=MARGIN,
)

# Size legend: circles drawn in paper coordinates with the same pixel diameters as the data bubbles
plot_w = FIG_W - MARGIN["l"] - MARGIN["r"]
plot_h = FIG_H - MARGIN["t"] - MARGIN["b"]
box_x0, box_x1, box_y0, box_y1 = 0.60, 0.78, 0.03, 0.35
fig.add_shape(
    type="rect",
    xref="paper",
    yref="paper",
    x0=box_x0,
    y0=box_y0,
    x1=box_x1,
    y1=box_y1,
    fillcolor=ELEVATED_BG,
    line={"color": INK_SOFT, "width": 0.5},
)
fig.add_annotation(
    text=POPULATION,
    xref="paper",
    yref="paper",
    x=box_x0 + 6 / plot_w,
    y=box_y1 - 5 / plot_h,
    showarrow=False,
    font={"size": 11, "color": INK},
    xanchor="left",
    yanchor="top",
)
cursor = box_y1 - 28 / plot_h  # top edge of the first reference bubble, below the title
cx = box_x0 + (6 + MAX_DIAMETER / 2) / plot_w
for share in REFERENCE_SHARES:
    d = MAX_DIAMETER * share**0.5
    ry, rx = d / 2 / plot_h, d / 2 / plot_w
    fig.add_shape(
        type="circle",
        xref="paper",
        yref="paper",
        x0=cx - rx,
        x1=cx + rx,
        y0=cursor - 2 * ry,
        y1=cursor,
        fillcolor=INK_SOFT,
        opacity=0.65,
        line={"color": PAGE_BG, "width": 0.75},
    )
    fig.add_annotation(
        text=f"{pop_max * share:.0f}M",
        xref="paper",
        yref="paper",
        x=cx + (MAX_DIAMETER / 2 + 8) / plot_w,
        y=cursor - ry,
        showarrow=False,
        font={"size": 10, "color": INK_SOFT},
        xanchor="left",
        yanchor="middle",
    )
    cursor -= 2 * ry + 5 / plot_h

# Save
fig.write_image(f"plot-{THEME}.png", width=FIG_W, height=FIG_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
