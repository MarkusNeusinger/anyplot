""" anyplot.ai
choropleth-basic: Choropleth Map with Regional Coloring
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-31
"""

import os

import pandas as pd
import plotly.express as px


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
NO_DATA = "#CFCDC4" if THEME == "light" else "#3A3A35"  # gray for regions without a value

# Imprint palette: sequential fields ramp (colored areas fill the plot), stops per theme
imprint_seq = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
COUNTRY = "Country (ISO-3)"  # role: region_id
LITERACY = "Adult literacy, latest year 2014 to 2024 (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("literacy.csv")
# Adult literacy in Africa, latest value of 2014 to 2024. Source: World Bank, World Development
# Indicators (CC BY 4.0). Countries absent here show as "No data".
df = pd.DataFrame(
    {
        COUNTRY: [
            "AGO", "BDI", "BEN", "BFA", "CAF", "CIV", "CMR", "COD", "EGY", "ETH",
            "GAB", "GHA", "GIN", "GMB", "GNB", "GNQ", "LSO", "MAR", "MDG", "MLI",
            "MOZ", "MRT", "MWI", "NAM", "NER", "NGA", "RWA", "SEN", "SLE", "SOM",
            "SWZ", "TCD", "TGO", "TUN", "TZA", "UGA", "ZAF", "ZMB", "ZWE",
        ],
        LITERACY: [
            68, 71, 51, 42, 42, 50, 73, 68, 80, 58,
            89, 76, 40, 52, 64, 89, 90, 64, 75, 36,
            62, 60, 75, 88, 36, 70, 79, 50, 44, 54,
            91, 31, 71, 86, 83, 74, 91, 72, 93,
        ],
    }
)  # fmt: skip

# Plot: reads only df and the constants above
fig = px.choropleth(
    df,
    locations=COUNTRY,
    color=LITERACY,
    color_continuous_scale=imprint_seq,
    range_color=(df[LITERACY].min(), df[LITERACY].max()),
    scope="africa",
    projection="natural earth",
    hover_data={COUNTRY: True},
)

fig.update_geos(
    showland=True,
    landcolor=NO_DATA,
    showocean=False,
    showlakes=False,
    showcountries=True,
    countrycolor=PAGE_BG,
    countrywidth=0.8,
    showcoastlines=True,
    coastlinecolor=PAGE_BG,
    coastlinewidth=0.8,
    showframe=False,
    fitbounds="locations",
    domain=dict(x=[0, 1], y=[0, 1]),
    bgcolor=PAGE_BG,
)

# Thin page-colored outlines keep neighbours of similar shade apart without competing with the fills
fig.update_traces(marker_line_width=0.8, marker_line_color=PAGE_BG)

fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin=dict(l=10, r=10, t=50, b=10),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    title=dict(
        text="choropleth-basic · python · plotly · anyplot.ai", font=dict(size=20, color=INK), x=0.5, xanchor="center"
    ),
    coloraxis_colorbar=dict(
        title=dict(
            text=LITERACY.replace(", latest", ",<br>latest").replace("2014 to", "2014<br>to"),
            font=dict(size=13, color=INK),
            side="top",
        ),
        x=0.03,
        xanchor="left",
        y=0.3,
        yanchor="middle",
        len=0.28,
        thickness=16,
        tickfont=dict(size=13, color=INK_SOFT),
        outlinewidth=0,
    ),
)

# "No data" key beside the color bar: a gray swatch in the land color of the countries without a value
fig.add_shape(
    type="rect", xref="paper", yref="paper", x0=0.15, x1=0.19, y0=0.185, y1=0.215, fillcolor=NO_DATA, line_width=0
)
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0.2,
    y=0.2,
    text="No data",
    showarrow=False,
    xanchor="left",
    font=dict(size=13, color=INK),
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
