"""anyplot.ai
scatter-map-geographic: Scatter Map with Geographic Points
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-18
"""

import os
import sys


script_dir = os.path.dirname(os.path.abspath(__file__))
while script_dir in sys.path:
    sys.path.remove(script_dir)

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BASEMAP_FILL = "#E5E3D8" if THEME == "light" else "#3A3935"
BASEMAP_STROKE = "#9C9A91" if THEME == "light" else "#5A5855"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
CITY = "City"  # role: tooltip label
LATITUDE = "Latitude"  # role: y position on the map, degrees
LONGITUDE = "Longitude"  # role: x position on the map, degrees
POPULATION = "Population (millions)"  # role: point size
REGION = "Region"  # role: point color (categorical)

# Data: major world cities with population and region
df = pd.DataFrame(
    [
        ("Tokyo", 35.6762, 139.6503, 37.4, "Asia"),
        ("Delhi", 28.7041, 77.1025, 32.9, "Asia"),
        ("Shanghai", 31.2304, 121.4737, 29.2, "Asia"),
        ("São Paulo", -23.5505, -46.6333, 22.4, "South America"),
        ("Mexico City", 19.4326, -99.1332, 21.9, "North America"),
        ("Cairo", 30.0444, 31.2357, 21.3, "Africa"),
        ("Mumbai", 19.076, 72.8777, 21.0, "Asia"),
        ("Beijing", 39.9042, 116.4074, 20.9, "Asia"),
        ("Dhaka", 23.8103, 90.4125, 20.3, "Asia"),
        ("Osaka", 34.6937, 135.5023, 19.2, "Asia"),
        ("New York", 40.7128, -74.006, 18.8, "North America"),
        ("Karachi", 24.8607, 67.0011, 16.5, "Asia"),
        ("Buenos Aires", -34.6037, -58.3816, 15.4, "South America"),
        ("Chongqing", 29.4316, 106.9123, 15.4, "Asia"),
        ("Istanbul", 41.0082, 28.9784, 15.2, "Europe"),
        ("Kolkata", 22.5726, 88.3639, 14.9, "Asia"),
        ("Manila", 14.5995, 120.9842, 14.2, "Asia"),
        ("Lagos", 6.5244, 3.3792, 14.1, "Africa"),
        ("Rio de Janeiro", -22.9068, -43.1729, 13.6, "South America"),
        ("Tianjin", 39.3434, 117.3616, 13.6, "Asia"),
        ("Kinshasa", -4.4419, 15.2663, 13.2, "Africa"),
        ("Guangzhou", 23.1291, 113.2644, 13.0, "Asia"),
        ("Los Angeles", 34.0522, -118.2437, 12.5, "North America"),
        ("Moscow", 55.7558, 37.6173, 12.5, "Europe"),
        ("Shenzhen", 22.5431, 114.0579, 12.4, "Asia"),
        ("Lahore", 31.5497, 74.3436, 12.3, "Asia"),
        ("Bangalore", 12.9716, 77.5946, 12.2, "Asia"),
        ("Paris", 48.8566, 2.3522, 11.0, "Europe"),
        ("Bogotá", 4.711, -74.0721, 10.9, "South America"),
        ("Jakarta", -6.2088, 106.8456, 10.8, "Asia"),
        ("Lima", -12.0464, -77.0428, 10.7, "South America"),
        ("Bangkok", 13.7563, 100.5018, 10.5, "Asia"),
        ("London", 51.5074, -0.1278, 9.5, "Europe"),
        ("Chennai", 13.0827, 80.2707, 9.3, "Asia"),
        ("Hyderabad", 17.385, 78.4867, 9.2, "Asia"),
        ("Nagoya", 35.1815, 136.9066, 9.1, "Asia"),
        ("Ho Chi Minh City", 10.8231, 106.6297, 8.8, "Asia"),
        ("Johannesburg", -26.2041, 28.0473, 5.8, "Africa"),
        ("Toronto", 43.6532, -79.3832, 6.2, "North America"),
        ("Sydney", -33.8688, 151.2093, 5.3, "Oceania"),
        ("Casablanca", 33.5731, -7.5898, 3.9, "Africa"),
        ("Addis Ababa", 9.032, 38.7469, 4.4, "Africa"),
        ("Nairobi", -1.2921, 36.8219, 4.0, "Africa"),
        ("Dar es Salaam", -6.8, 39.2069, 4.7, "Africa"),
    ],
    columns=[CITY, LATITUDE, LONGITUDE, POPULATION, REGION],
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
world = alt.topo_feature("https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json", "countries")

# Zoom and pan controls: sliders bound to the projection scale and rotation (HTML output)
zoom = alt.param(name="zoom", value=1, bind=alt.binding_range(min=1, max=8, step=0.1, name="Zoom "))
pan_lon = alt.param(name="pan_lon", value=0, bind=alt.binding_range(min=-180, max=180, step=1, name="Pan longitude "))
pan_lat = alt.param(name="pan_lat", value=0, bind=alt.binding_range(min=-60, max=60, step=1, name="Pan latitude "))
projection = {
    "type": "naturalEarth1",
    "scale": alt.expr("124 * zoom"),
    "translate": [400, 228],
    "rotate": alt.expr("[-pan_lon, -pan_lat, 0]"),
}

basemap = (
    alt.Chart(world)
    .mark_geoshape(fill=BASEMAP_FILL, stroke=BASEMAP_STROKE, strokeWidth=0.4)
    .project(**projection)
    .add_params(zoom, pan_lon, pan_lat)
)

points = (
    alt.Chart(df)
    .mark_circle(opacity=0.75, stroke=PAGE_BG, strokeWidth=0.6)
    .encode(
        longitude=alt.Longitude(LONGITUDE.translate(ESCAPE), type="quantitative"),
        latitude=alt.Latitude(LATITUDE.translate(ESCAPE), type="quantitative"),
        size=alt.Size(
            POPULATION.translate(ESCAPE),
            type="quantitative",
            title=POPULATION,
            scale=alt.Scale(range=[30, 450]),
            legend=alt.Legend(
                titleFontSize=11,
                labelFontSize=10,
                orient="bottom-left",
                offset=4,
                symbolFillColor=INK_SOFT,
                symbolStrokeColor=PAGE_BG,
                symbolOpacity=0.75,
            ),
        ),
        color=alt.Color(
            REGION.translate(ESCAPE),
            type="nominal",
            title=REGION,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(titleFontSize=11, labelFontSize=10, orient="top-right", offset=4, symbolType="circle"),
        ),
        tooltip=[
            alt.Tooltip(CITY.translate(ESCAPE), title=CITY),
            alt.Tooltip(POPULATION.translate(ESCAPE), title=POPULATION),
            alt.Tooltip(REGION.translate(ESCAPE), title=REGION),
        ],
    )
    .project(**projection)
)

chart = (
    alt.layer(basemap, points)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="scatter-map-geographic · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
    )
    .configure_view(stroke=None, fill=PAGE_BG)
    .configure_legend(
        padding=6,
        cornerRadius=0,
        fillColor=PAGE_BG,
        strokeColor=INK_SOFT,
        strokeWidth=1,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
