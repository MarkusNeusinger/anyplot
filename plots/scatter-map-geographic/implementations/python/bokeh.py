"""anyplot.ai
scatter-map-geographic: Scatter Map with Geographic Points
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper, WMTSTileSource
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (colored points on the page), stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
CITY = "City"  # role: label
LATITUDE = "Latitude (°)"  # role: latitude
LONGITUDE = "Longitude (°)"  # role: longitude
ELEVATION = "Elevation (m)"  # role: value
POPULATION = "Population (millions)"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("places.csv")
df = pd.DataFrame(
    {
        CITY: [
            "New York",
            "Los Angeles",
            "Chicago",
            "Houston",
            "Phoenix",
            "Philadelphia",
            "San Antonio",
            "San Diego",
            "Dallas",
            "San Jose",
            "London",
            "Paris",
            "Berlin",
            "Madrid",
            "Rome",
            "Tokyo",
            "Beijing",
            "Shanghai",
            "Mumbai",
            "Sydney",
            "São Paulo",
            "Mexico City",
            "Cairo",
            "Lagos",
            "Johannesburg",
            "Toronto",
            "Vancouver",
            "Montreal",
            "Buenos Aires",
            "Lima",
        ],
        LATITUDE: [
            40.71,
            34.05,
            41.88,
            29.76,
            33.45,
            39.95,
            29.42,
            32.72,
            32.78,
            37.34,
            51.51,
            48.86,
            52.52,
            40.42,
            41.90,
            35.68,
            39.90,
            31.23,
            19.08,
            -33.87,
            -23.55,
            19.43,
            30.04,
            6.52,
            -26.20,
            43.65,
            49.28,
            45.50,
            -34.60,
            -12.05,
        ],
        LONGITUDE: [
            -74.01,
            -118.24,
            -87.63,
            -95.37,
            -112.07,
            -75.17,
            -98.49,
            -117.16,
            -96.80,
            -121.89,
            -0.13,
            2.35,
            13.40,
            -3.70,
            12.50,
            139.69,
            116.41,
            121.47,
            72.88,
            151.21,
            -46.63,
            -99.13,
            31.24,
            3.38,
            28.04,
            -79.38,
            -123.12,
            -73.57,
            -58.38,
            -77.03,
        ],
        POPULATION: [
            8.3,
            3.9,
            2.7,
            2.3,
            1.6,
            1.6,
            1.5,
            1.4,
            1.3,
            1.0,
            8.9,
            2.2,
            3.6,
            3.2,
            2.9,
            13.9,
            21.5,
            24.9,
            20.7,
            5.3,
            12.3,
            8.9,
            10.2,
            15.4,
            5.8,
            2.9,
            0.7,
            1.8,
            3.1,
            10.5,
        ],
        ELEVATION: [
            10,
            71,
            182,
            15,
            340,
            12,
            198,
            19,
            131,
            25,
            11,
            35,
            34,
            657,
            21,
            40,
            55,
            4,
            14,
            58,
            760,
            2240,
            75,
            41,
            1753,
            76,
            0,
            47,
            25,
            154,
        ],
    }
)

# Plot: reads only df and the constants above
EARTH_RADIUS = 6378137  # Web Mercator sphere radius in meters
PX_PER_ROOT_MILLION = 12.4  # circle diameter in px per sqrt(million people): area is proportional to population
SIZE_KEY_VALUES = (1, 10, 25)  # population values (millions) shown in the size key
TILE_ALPHA = 0.5 if THEME == "light" else 0.25  # basemap opacity over the page color

df["x"] = np.radians(df[LONGITUDE]) * EARTH_RADIUS
df["y"] = np.log(np.tan(np.pi / 4 + np.radians(df[LATITUDE]) / 2)) * EARTH_RADIUS
df["marker"] = PX_PER_ROOT_MILLION * np.sqrt(df[POPULATION])
source = ColumnDataSource(df)

# View: data extent with padding, aspect kept by Web Mercator
pad_x = (df["x"].max() - df["x"].min()) * 0.06
span_y_total = df["y"].max() - df["y"].min()
pad_y = span_y_total * 0.08

p = figure(
    width=3200,
    height=1800,
    x_axis_type="mercator",
    y_axis_type="mercator",
    x_range=(df["x"].min() - pad_x, df["x"].max() + pad_x),
    y_range=(df["y"].min() - span_y_total * 0.27, df["y"].max() + pad_y),
    match_aspect=True,
    title="scatter-map-geographic · python · bokeh · anyplot.ai",
    x_axis_label="Longitude (°)",
    y_axis_label="Latitude (°)",
    tools="pan,wheel_zoom,box_zoom,reset,save",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Quiet topographic basemap, translucent over the page color so the points stay the loudest layer
p.add_tile(
    WMTSTileSource(
        url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{Z}/{Y}/{X}", max_zoom=8
    ),
    alpha=TILE_ALPHA,
)

color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=df[ELEVATION].min(), high=df[ELEVATION].max())

cities = p.scatter(
    x="x",
    y="y",
    source=source,
    size="marker",
    fill_color={"field": ELEVATION, "transform": color_mapper},
    fill_alpha=1.0,
    line_color=INK,
    line_width=2,
)
p.add_tools(
    HoverTool(
        renderers=[cities],
        tooltips=[
            ("City", f"@{{{CITY}}}"),
            (POPULATION, f"@{{{POPULATION}}}{{0.0}}"),
            (ELEVATION, f"@{{{ELEVATION}}}"),
            ("Coordinates", f"(@{{{LATITUDE}}}, @{{{LONGITUDE}}})"),
        ],
    )
)

p.add_layout(
    ColorBar(
        color_mapper=color_mapper,
        title=ELEVATION,
        title_text_font_size="30pt",
        title_text_color=INK,
        major_label_text_font_size="26pt",
        major_label_text_color=INK_SOFT,
        label_standoff=15,
        background_fill_color=PAGE_BG,
        bar_line_color=INK_SOFT,
        major_tick_line_color=INK_SOFT,
        width=50,
        height=700,
        margin=20,
    ),
    "right",
)

# Size legend: reference markers drawn at the data markers' real pixel sizes, in the empty south-Pacific band
span_y = df["y"].max() - df["y"].min()
key_left = df["x"].min() - pad_x * 0.6
key_top = df["y"].min() - span_y * 0.02
key_bottom = df["y"].min() - span_y * 0.245
key_width = (df["x"].max() - df["x"].min()) * 0.3
p.rect(
    x=key_left + key_width / 2,
    y=(key_top + key_bottom) / 2,
    width=key_width,
    height=key_top - key_bottom,
    fill_color=ELEVATED_BG,
    fill_alpha=0.92,
    line_color=INK_SOFT,
    line_width=2,
)
p.text(
    x=[key_left + key_width * 0.04],
    y=[key_top - span_y * 0.015],
    text=[POPULATION],
    text_font_size="26pt",
    text_color=INK,
    text_baseline="top",
)
for k, ref in enumerate(SIZE_KEY_VALUES):
    mx = key_left + key_width * (0.1 + 0.3 * k)
    my = key_bottom + (key_top - key_bottom) * 0.32
    p.scatter(
        x=[mx],
        y=[my],
        size=float(PX_PER_ROOT_MILLION * math.sqrt(ref)),
        fill_color=INK_SOFT,
        fill_alpha=0.35,
        line_color=INK,
        line_width=2,
    )
    p.text(
        x=[mx + key_width * 0.07],
        y=[my],
        text=[f"{ref}"],
        text_font_size="26pt",
        text_color=INK_SOFT,
        text_baseline="middle",
    )

# Basemap credit in the lower-right corner of the map
p.add_layout(
    Label(
        x=df["x"].max() + pad_x * 0.95,
        y=df["y"].min() - span_y_total * 0.265,
        text="Basemap: USGS The National Map",
        text_font_size="22pt",
        text_color=INK,
        text_align="right",
        background_fill_color=PAGE_BG,
        background_fill_alpha=0.75,
    )
)

# Chrome
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.outline_line_width = 2

# Save interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(5)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
