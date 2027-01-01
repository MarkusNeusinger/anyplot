"""anyplot.ai
scatter-map-geographic: Scatter Map with Geographic Points
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import sys


script_dir = os.path.dirname(os.path.abspath(__file__))
while script_dir in sys.path:
    sys.path.remove(script_dir)

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BASEMAP_FILL = "#E5E3D8" if THEME == "light" else "#3A3935"
BASEMAP_STROKE = "#9C9A91" if THEME == "light" else "#5A5855"

# Imprint palette: all eight positions, one per region in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CITY = "City"  # role: label
LATITUDE = "Latitude"  # role: latitude
LONGITUDE = "Longitude"  # role: longitude
POPULATION = "Population (millions)"  # role: size
REGION = "Region"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("cities.csv")
df = pd.DataFrame(
    [
        ("Tokyo", 35.6762, 139.6503, 37.4, "Asia"),
        ("Delhi", 28.7041, 77.1025, 32.9, "Asia"),
        ("Shanghai", 31.2304, 121.4737, 29.2, "Asia"),
        ("Mumbai", 19.076, 72.8777, 21.0, "Asia"),
        ("Beijing", 39.9042, 116.4074, 20.9, "Asia"),
        ("Dhaka", 23.8103, 90.4125, 20.3, "Asia"),
        ("Osaka", 34.6937, 135.5023, 19.2, "Asia"),
        ("Karachi", 24.8607, 67.0011, 16.5, "Asia"),
        ("Chongqing", 29.4316, 106.9123, 15.4, "Asia"),
        ("Kolkata", 22.5726, 88.3639, 14.9, "Asia"),
        ("Manila", 14.5995, 120.9842, 14.2, "Asia"),
        ("Tianjin", 39.3434, 117.3616, 13.6, "Asia"),
        ("Guangzhou", 23.1291, 113.2644, 13.0, "Asia"),
        ("Shenzhen", 22.5431, 114.0579, 12.4, "Asia"),
        ("Lahore", 31.5497, 74.3436, 12.3, "Asia"),
        ("Bangalore", 12.9716, 77.5946, 12.2, "Asia"),
        ("Jakarta", -6.2088, 106.8456, 10.8, "Asia"),
        ("Bangkok", 13.7563, 100.5018, 10.5, "Asia"),
        ("Chennai", 13.0827, 80.2707, 9.3, "Asia"),
        ("Hyderabad", 17.385, 78.4867, 9.2, "Asia"),
        ("Nagoya", 35.1815, 136.9066, 9.1, "Asia"),
        ("Ho Chi Minh City", 10.8231, 106.6297, 8.8, "Asia"),
        ("Cairo", 30.0444, 31.2357, 21.3, "Africa"),
        ("Lagos", 6.5244, 3.3792, 14.1, "Africa"),
        ("Kinshasa", -4.4419, 15.2663, 13.2, "Africa"),
        ("Johannesburg", -26.2041, 28.0473, 5.8, "Africa"),
        ("Casablanca", 33.5731, -7.5898, 3.9, "Africa"),
        ("Addis Ababa", 9.032, 38.7469, 4.4, "Africa"),
        ("Nairobi", -1.2921, 36.8219, 4.0, "Africa"),
        ("Dar es Salaam", -6.8, 39.2069, 4.7, "Africa"),
        ("Istanbul", 41.0082, 28.9784, 15.2, "Europe"),
        ("Moscow", 55.7558, 37.6173, 12.5, "Europe"),
        ("Paris", 48.8566, 2.3522, 11.0, "Europe"),
        ("London", 51.5074, -0.1278, 9.5, "Europe"),
        ("Mexico City", 19.4326, -99.1332, 21.9, "North America"),
        ("New York", 40.7128, -74.006, 18.8, "North America"),
        ("Los Angeles", 34.0522, -118.2437, 12.5, "North America"),
        ("Toronto", 43.6532, -79.3832, 6.2, "North America"),
        ("São Paulo", -23.5505, -46.6333, 22.4, "South America"),
        ("Buenos Aires", -34.6037, -58.3816, 15.4, "South America"),
        ("Rio de Janeiro", -22.9068, -43.1729, 13.6, "South America"),
        ("Bogotá", 4.711, -74.0721, 10.9, "South America"),
        ("Lima", -12.0464, -77.0428, 10.7, "South America"),
        ("Sydney", -33.8688, 151.2093, 5.3, "Oceania"),
    ],
    columns=[CITY, LATITUDE, LONGITUDE, POPULATION, REGION],
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
title = "World Major Cities · scatter-map-geographic · python · altair · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title)))
size_legend_values = list(range(10, int(df[POPULATION].max()) + 1, 10))

# Country outlines: Natural Earth 110m via vega-datasets (Crimea is part of Ukraine there)
world = alt.topo_feature("https://cdn.jsdelivr.net/npm/vega-datasets@2/data/world-110m.json", "countries")

basemap = alt.Chart(world).mark_geoshape(fill=BASEMAP_FILL, stroke=BASEMAP_STROKE, strokeWidth=0.25)

points = (
    alt.Chart(df)
    .mark_circle(opacity=0.75, stroke=PAGE_BG, strokeWidth=0.75)
    .encode(
        longitude=alt.Longitude(LONGITUDE.translate(ESCAPE), type="quantitative"),
        latitude=alt.Latitude(LATITUDE.translate(ESCAPE), type="quantitative"),
        size=alt.Size(
            POPULATION.translate(ESCAPE),
            type="quantitative",
            title=POPULATION,
            scale=alt.Scale(range=[35, 500]),
            legend=alt.Legend(
                title=POPULATION,
                values=size_legend_values,
                symbolFillColor=INK_SOFT,
                symbolOpacity=1,
                orient="none",
                legendX=8,
                legendY=314,
            ),
        ),
        color=alt.Color(
            REGION.translate(ESCAPE),
            type="nominal",
            title=REGION,
            sort=None,
            scale=alt.Scale(domain=df[REGION].unique().tolist(), range=IMPRINT_PALETTE),
            legend=alt.Legend(title=REGION, orient="none", legendX=8, legendY=182),
        ),
        tooltip=[
            alt.Tooltip(CITY.translate(ESCAPE), type="nominal", title=CITY),
            alt.Tooltip(POPULATION.translate(ESCAPE), type="quantitative", title=POPULATION),
            alt.Tooltip(REGION.translate(ESCAPE), type="nominal", title=REGION),
        ],
    )
)

# Zoom and pan: .interactive() does not apply to geo projections, so an invisible layer in pixel
# space carries a scale-bound interval selection whose view domain drives the projection
MAP_W, MAP_H = 800, 450
view = alt.selection_interval(bind="scales", encodings=["x", "y"], name="view")
pixel_frame = pd.DataFrame({"px": [0, MAP_W], "py": [0, MAP_H]})
pan_zoom = (
    alt.Chart(pixel_frame)
    .mark_point(opacity=0)
    .encode(
        x=alt.X("px:Q", scale=alt.Scale(domain=[0, MAP_W]), axis=None),
        y=alt.Y("py:Q", scale=alt.Scale(domain=[MAP_H, 0]), axis=None),
    )
    .add_params(view)
)
view_x = f"(view && view['px'] ? view['px'] : [0, {MAP_W}])"
view_y = f"(view && view['py'] ? view['py'] : [{MAP_H}, 0])"
zoom_factor = f"({MAP_W} / ({view_x}[1] - {view_x}[0]))"
projection_scale = alt.expr(f"132 * {zoom_factor}")
projection_translate = alt.expr(
    f"[({MAP_W / 2} - {view_x}[0]) * {zoom_factor}, ({MAP_H / 2 - 6} - min({view_y}[0], {view_y}[1])) * {zoom_factor}]"
)

chart = (
    alt.layer(basemap, points, pan_zoom)
    .project(type="naturalEarth1", scale=projection_scale, translate=projection_translate)
    .properties(
        width=MAP_W,
        height=MAP_H,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(text=title, fontSize=title_fontsize, anchor="middle", color=INK),
        background=PAGE_BG,
    )
    .configure_view(stroke=None, fill=PAGE_BG)
    .configure_legend(
        padding=6,
        cornerRadius=0,
        fillColor=PAGE_BG,
        strokeColor=INK_SOFT,
        strokeWidth=0.5,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=11,
    )
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
