"""anyplot.ai
bubble-map-geographic: Bubble Map with Sized Geographic Markers
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os
import sys

import pandas as pd
from PIL import Image


# Work around filename shadowing the altair library
sys.path.pop(0)
import altair as alt


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LAND_FILL = "#E8E4DC" if THEME == "light" else "#2C2C28"
LAND_STROKE = "#B0AFA8" if THEME == "light" else "#4A4A44"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DAM = "Dam"  # role: label
COUNTRY = "Country"  # role: label
LATITUDE = "Latitude"  # role: latitude
LONGITUDE = "Longitude"  # role: longitude
CAPACITY = "Installed capacity (GW)"  # role: value
CONTINENT = "Continent"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("dams.csv")
# The largest hydroelectric dams by installed capacity (approximate public figures)
dams = [
    ("Three Gorges", "China", 30.82, 111.00, 22.5, "Asia"),
    ("Baihetan", "China", 27.22, 102.90, 16.0, "Asia"),
    ("Itaipu", "Brazil / Paraguay", -25.41, -54.59, 14.0, "South America"),
    ("Xiluodu", "China", 28.26, 103.65, 13.9, "Asia"),
    ("Belo Monte", "Brazil", -3.13, -51.78, 11.2, "South America"),
    ("Guri", "Venezuela", 7.77, -62.99, 10.2, "South America"),
    ("Wudongde", "China", 26.34, 102.62, 10.2, "Asia"),
    ("Tucuruí", "Brazil", -3.83, -49.65, 8.4, "South America"),
    ("Grand Coulee", "United States", 47.96, -118.98, 6.8, "North America"),
    ("Xiangjiaba", "China", 28.64, 104.40, 6.4, "Asia"),
    ("Sayano-Shushenskaya", "Russia", 52.83, 91.37, 6.4, "Asia"),
    ("Longtan", "China", 25.03, 107.05, 6.4, "Asia"),
    ("Krasnoyarsk", "Russia", 55.94, 92.29, 6.0, "Asia"),
    ("Nuozhadu", "China", 22.64, 100.42, 5.9, "Asia"),
    ("Robert-Bourassa", "Canada", 53.78, -77.43, 5.6, "North America"),
    ("Churchill Falls", "Canada", 53.53, -63.97, 5.4, "North America"),
    ("Bratsk", "Russia", 56.28, 101.80, 4.5, "Asia"),
    ("Jirau", "Brazil", -9.33, -64.72, 3.8, "South America"),
]
df = pd.DataFrame(dams, columns=[DAM, COUNTRY, LATITUDE, LONGITUDE, CAPACITY, CONTINENT])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TITLE = "Largest Hydroelectric Dams · bubble-map-geographic · python · altair · anyplot.ai"
PROJECTION = {"type": "equirectangular"}

# World map basemap via vega-datasets CDN (no local package required)
world_url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/world-110m.json"
countries = alt.topo_feature(world_url, "countries")

# Base map layer: country boundaries, quieter than the bubbles
base_map = alt.Chart(countries).mark_geoshape(fill=LAND_FILL, stroke=LAND_STROKE, strokeWidth=0.4).project(**PROJECTION)

# Bubble layer: Vega-Lite size is area, so a scale from zero keeps area proportional to capacity
bubbles = (
    alt.Chart(df.sort_values(CAPACITY, ascending=False))
    .mark_circle(opacity=0.65, stroke=PAGE_BG, strokeWidth=0.6)
    .encode(
        longitude=alt.Longitude(LONGITUDE.translate(ESCAPE), type="quantitative"),
        latitude=alt.Latitude(LATITUDE.translate(ESCAPE), type="quantitative"),
        size=alt.Size(
            CAPACITY.translate(ESCAPE),
            type="quantitative",
            title=CAPACITY,
            scale=alt.Scale(domain=[0, df[CAPACITY].max()], range=[0, 1100], type="linear", zero=True),
            legend=alt.Legend(orient="right", offset=8, values=[5, 10, 20], symbolFillColor=IMPRINT_PALETTE[0]),
        ),
        color=alt.Color(
            CONTINENT.translate(ESCAPE),
            type="nominal",
            title=CONTINENT,
            sort=None,
            scale=alt.Scale(domain=list(df[CONTINENT].unique()), range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="right", offset=8),
        ),
        tooltip=[
            alt.Tooltip(DAM.translate(ESCAPE), title=DAM),
            alt.Tooltip(COUNTRY.translate(ESCAPE), title=COUNTRY),
            alt.Tooltip(CAPACITY.translate(ESCAPE), title=CAPACITY, format=".1f"),
        ],
    )
    .project(**PROJECTION)
)

chart = (
    (base_map + bubbles)
    .properties(
        title=alt.Title(text=TITLE, fontSize=15, anchor="middle", color=INK),
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        titleColor=INK,
        labelColor=INK_SOFT,
        titleFontSize=11,
        labelFontSize=10,
        padding=6,
        cornerRadius=4,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) to the canonical 3200 x 1800 canvas
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
