""" anyplot.ai
scatter-map-geographic: Scatter Map with Geographic Points
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import math
import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LAND_COLOR = "#ECE9DD" if THEME == "light" else "#252522"
BORDER_COLOR = "#CFCBBD" if THEME == "light" else "#3C3C37"

# Imprint sequential marks ramp (starts at the brand green)
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
SIZE_KEY = [10, 100, 1000]  # reference populations (millions) drawn in the size legend
MIN_DIAMETER = 3.5  # marker diameter in px for a vanishing population
DIAMETER_SPAN = 9.5  # extra px for a population of the largest reference value

# Column names, written as the axis and legend titles should read
COUNTRY = "Country"  # role: label
LATITUDE = "Capital latitude (°)"  # role: latitude
LONGITUDE = "Capital longitude (°)"  # role: longitude
PM25 = "Mean PM2.5 exposure, 2023 (µg/m³)"  # role: value
POPULATION = "Population (millions)"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("sensors.csv")
# Population-weighted mean PM2.5 exposure and population, 2023 (World Bank, CC BY 4.0),
# drawn at each country's capital.
df = pd.DataFrame(
    [
        ("Canada", 45.42, -75.70, 7, 40),
        ("United States", 38.90, -77.04, 7, 337),
        ("Mexico", 19.43, -99.13, 17, 130),
        ("Guatemala", 14.63, -90.51, 30, 18),
        ("Colombia", 4.71, -74.07, 18, 52),
        ("Ecuador", -0.18, -78.47, 19, 18),
        ("Peru", -12.05, -77.04, 31, 34),
        ("Brazil", -15.79, -47.88, 13, 211),
        ("Chile", -33.45, -70.67, 23, 20),
        ("Argentina", -34.60, -58.38, 14, 46),
        ("Iceland", 64.15, -21.94, 5, 0.4),
        ("Ireland", 53.35, -6.26, 8, 5),
        ("United Kingdom", 51.51, -0.13, 9, 69),
        ("France", 48.86, 2.35, 8, 69),
        ("Spain", 40.42, -3.70, 10, 48),
        ("Italy", 41.90, 12.50, 14, 59),
        ("Germany", 52.52, 13.40, 9, 83),
        ("Poland", 52.23, 21.01, 17, 37),
        ("Norway", 59.91, 10.75, 6, 6),
        ("Finland", 60.17, 24.94, 5, 6),
        ("Greece", 37.98, 23.73, 14, 10),
        ("Türkiye", 39.93, 32.86, 26, 85),
        ("Morocco", 34.02, -6.84, 19, 38),
        ("Egypt", 30.04, 31.24, 43, 115),
        ("Senegal", 14.72, -17.47, 42, 18),
        ("Ghana", 5.60, -0.19, 28, 34),
        ("Nigeria", 9.08, 7.40, 66, 228),
        ("Ethiopia", 9.03, 38.74, 24, 129),
        ("Kenya", -1.29, 36.82, 20, 55),
        ("South Africa", -25.75, 28.19, 28, 63),
        ("Saudi Arabia", 24.71, 46.68, 74, 34),
        ("Pakistan", 33.69, 73.05, 58, 248),
        ("India", 28.61, 77.21, 54, 1438),
        ("Bangladesh", 23.81, 90.41, 69, 171),
        ("China", 39.90, 116.41, 32, 1411),
        ("Mongolia", 47.89, 106.91, 43, 3),
        ("South Korea", 37.57, 126.98, 22, 52),
        ("Japan", 35.68, 139.69, 11, 125),
        ("Thailand", 13.76, 100.50, 23, 72),
        ("Vietnam", 21.03, 105.85, 25, 100),
        ("Philippines", 14.60, 120.98, 22, 115),
        ("Indonesia", -6.21, 106.85, 21, 281),
        ("Australia", -35.28, 149.13, 6, 27),
        ("New Zealand", -41.29, 174.78, 7, 5),
    ],
    columns=[COUNTRY, LATITUDE, LONGITUDE, PM25, POPULATION],
)

# Plot
size_ref = max(df[POPULATION].max(), SIZE_KEY[-1])


def diameter(population):
    return MIN_DIAMETER + DIAMETER_SPAN * math.sqrt(population / size_ref)


fig = go.Figure()

fig.add_trace(
    go.Scattergeo(
        lat=df[LATITUDE],
        lon=df[LONGITUDE],
        mode="markers",
        marker={
            "size": [diameter(p) for p in df[POPULATION]],
            "sizemode": "diameter",
            "color": df[PM25],
            "colorscale": SEQ_MARKS,
            "cmin": df[PM25].min(),
            "cmax": df[PM25].max(),
            "colorbar": {
                "title": {"text": PM25, "side": "right", "font": {"size": 10, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "orientation": "v",
                "len": 0.5,
                "y": 0.93,
                "yanchor": "top",
                "thickness": 12,
                "x": 0.93,
                "outlinewidth": 0,
            },
            "line": {"width": 0.5, "color": PAGE_BG},
            "opacity": 1,
        },
        customdata=df[[COUNTRY, PM25, POPULATION]],
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>PM2.5: %{customdata[1]:.0f} µg/m³"
            "<br>Population: %{customdata[2]:,.1f} million<extra></extra>"
        ),
        showlegend=False,
    )
)

# Size key: circles at the same diameters as the points, on a small hidden axis pair
fig.add_trace(
    go.Scatter(
        x=[0] * len(SIZE_KEY),
        y=list(range(len(SIZE_KEY) - 1, -1, -1)),
        mode="markers+text",
        text=[f"{v:,}" for v in SIZE_KEY],
        textposition="middle right",
        textfont={"size": 10, "color": INK_SOFT},
        marker={
            "size": [diameter(v) for v in SIZE_KEY],
            "sizemode": "diameter",
            "color": "rgba(0,0,0,0)",
            "line": {"width": 1.2, "color": INK_SOFT},
        },
        xaxis="x2",
        yaxis="y2",
        hoverinfo="skip",
        showlegend=False,
    )
)

fig.update_layout(
    autosize=False,
    title={
        "text": "scatter-map-geographic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    geo={
        "domain": {"x": [0.0, 0.88], "y": [0.0, 1.0]},
        "projection_type": "natural earth",
        "lonaxis": {"range": [-180, 180]},
        "center": {"lon": 0},
        "showland": True,
        "landcolor": LAND_COLOR,
        "showocean": False,
        "showcoastlines": True,
        "coastlinecolor": BORDER_COLOR,
        "coastlinewidth": 0.6,
        "showcountries": True,
        "countrycolor": BORDER_COLOR,
        "countrywidth": 0.4,
        "showlakes": False,
        "showframe": False,
        "bgcolor": PAGE_BG,
    },
    xaxis2={"domain": [0.895, 0.985], "range": [-0.5, 3.2], "visible": False},
    yaxis2={"domain": [0.08, 0.3], "range": [-0.6, 2.6], "visible": False},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 20, "r": 20, "t": 50, "b": 40},
    font={"color": INK},
)

fig.add_annotation(
    x=0.94,
    y=0.335,
    xref="paper",
    yref="paper",
    text=f"<b>{POPULATION}</b>",
    showarrow=False,
    font={"size": 10, "color": INK},
    xanchor="center",
    yanchor="bottom",
)
fig.add_annotation(
    x=0.01,
    y=-0.02,
    xref="paper",
    yref="paper",
    text="Source: World Bank, 2023 (CC BY 4.0). Points at national capitals.",
    showarrow=False,
    font={"size": 9, "color": INK_SOFT},
    xanchor="left",
    yanchor="top",
)

# Save as PNG and HTML
script_dir = os.path.dirname(os.path.abspath(__file__))
fig.write_image(os.path.join(script_dir, f"plot-{THEME}.png"), width=800, height=450, scale=4)
fig.write_html(os.path.join(script_dir, f"plot-{THEME}.html"), include_plotlyjs="cdn")
