"""anyplot.ai
cartogram-area-distortion: Cartogram with Area Distortion by Data Value
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-07
"""

import json
import os
import sys
import time
import urllib.request
from itertools import pairwise
from pathlib import Path


# Prevent this script (bokeh.py) from shadowing the installed bokeh package when
# Python adds its own directory to sys.path[0] on direct invocation.
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    BasicTicker,
    ColorBar,
    ColumnDataSource,
    HoverTool,
    Label,
    LabelSet,
    LinearColorMapper,
    Range1d,
    Title,
)
from bokeh.plotting import figure
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: first categorical position, used for the outline-free single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored circles on the page), sampled at 256 even steps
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


def luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB color."""
    lin = [
        (c / 255 / 12.92) if c / 255 <= 0.03928 else ((c / 255 + 0.055) / 1.055) ** 2.4
        for c in (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    """WCAG contrast ratio between two #RRGGBB colors."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def albers(lon, lat, lon0, lat0, par1, par2):
    """Albers equal-area conic projection on the unit sphere (x east, y north)."""
    lam = np.radians((np.asarray(lon, float) - lon0 + 180) % 360 - 180)
    phi, phi0, phi1, phi2 = (np.radians(v) for v in (np.asarray(lat, float), lat0, par1, par2))
    n = (np.sin(phi1) + np.sin(phi2)) / 2
    c = np.cos(phi1) ** 2 + 2 * n * np.sin(phi1)
    rho = np.sqrt(c - 2 * n * np.sin(phi)) / n
    rho0 = np.sqrt(c - 2 * n * np.sin(phi0)) / n
    return rho * np.sin(n * lam), rho0 - rho * np.cos(n * lam)


# Constants
GEOMETRY_URL = "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"
# Projection per region: lon0, lat0, standard parallels, scale; Alaska and Hawaii become insets
PROJECTIONS = {
    "conus": (-96.0, 37.5, 29.5, 45.5, 1.0),
    "Alaska": (-154.0, 50.0, 55.0, 65.0, 0.35),
    "Hawaii": (-157.0, 3.0, 8.0, 18.0, 1.0),
}
FRAME_W, FRAME_H = 2880, 1650  # plot frame in pixels; data units are pixels, so circles stay round
SIZE_PER_ROOT = 27.0  # circle radius in pixels per sqrt(million people): area is proportional to population
GAP = 5.0  # clear space kept between neighbouring circles, in pixels
LABEL_MIN_RADIUS = 28.0  # circles smaller than this stay unlabeled
FOCAL_COUNT = 5  # most populous regions drawn with a heavy stroke

# Columns: set these to your table's column names
STATE = "State"  # role: region
ABBR = "Abbreviation"  # role: label
POPULATION = "Population (millions)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("states.csv")
df = pd.DataFrame(
    {
        STATE: [
            "Alabama",
            "Alaska",
            "Arizona",
            "Arkansas",
            "California",
            "Colorado",
            "Connecticut",
            "Delaware",
            "Florida",
            "Georgia",
            "Hawaii",
            "Idaho",
            "Illinois",
            "Indiana",
            "Iowa",
            "Kansas",
            "Kentucky",
            "Louisiana",
            "Maine",
            "Maryland",
            "Massachusetts",
            "Michigan",
            "Minnesota",
            "Mississippi",
            "Missouri",
            "Montana",
            "Nebraska",
            "Nevada",
            "New Hampshire",
            "New Jersey",
            "New Mexico",
            "New York",
            "North Carolina",
            "North Dakota",
            "Ohio",
            "Oklahoma",
            "Oregon",
            "Pennsylvania",
            "Rhode Island",
            "South Carolina",
            "South Dakota",
            "Tennessee",
            "Texas",
            "Utah",
            "Vermont",
            "Virginia",
            "Washington",
            "West Virginia",
            "Wisconsin",
            "Wyoming",
        ],
        ABBR: [
            "AL",
            "AK",
            "AZ",
            "AR",
            "CA",
            "CO",
            "CT",
            "DE",
            "FL",
            "GA",
            "HI",
            "ID",
            "IL",
            "IN",
            "IA",
            "KS",
            "KY",
            "LA",
            "ME",
            "MD",
            "MA",
            "MI",
            "MN",
            "MS",
            "MO",
            "MT",
            "NE",
            "NV",
            "NH",
            "NJ",
            "NM",
            "NY",
            "NC",
            "ND",
            "OH",
            "OK",
            "OR",
            "PA",
            "RI",
            "SC",
            "SD",
            "TN",
            "TX",
            "UT",
            "VT",
            "VA",
            "WA",
            "WV",
            "WI",
            "WY",
        ],
        POPULATION: [
            5.1,
            0.7,
            7.4,
            3.0,
            39.0,
            5.8,
            3.6,
            1.0,
            22.6,
            11.0,
            1.4,
            2.0,
            12.6,
            6.8,
            3.2,
            2.9,
            4.5,
            4.6,
            1.4,
            6.2,
            7.0,
            10.0,
            5.7,
            2.9,
            6.2,
            1.1,
            2.0,
            3.2,
            1.4,
            9.3,
            2.1,
            19.7,
            10.7,
            0.8,
            11.8,
            4.0,
            4.2,
            13.0,
            1.1,
            5.3,
            0.9,
            7.1,
            30.5,
            3.4,
            0.6,
            8.6,
            7.7,
            1.8,
            5.9,
            0.6,
        ],
    }
)

# Plot: reads only df and the constants above
# Original state outlines (the undistorted geography), fetched once as GeoJSON
request = urllib.request.Request(GEOMETRY_URL, headers={"User-Agent": "anyplot.ai"})
with urllib.request.urlopen(request, timeout=30) as response:
    features = {f["properties"]["name"]: f["geometry"] for f in json.load(response)["features"]}

# Project every state's polygons; Alaska and Hawaii get their own conic projection as insets
outlines = {}  # state -> list of polygons, each a list of (x, y) rings
for state in df[STATE]:
    geom = features[state]
    polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    lon0, lat0, par1, par2, scale = PROJECTIONS.get(state, PROJECTIONS["conus"])
    projected = []
    for polygon in polygons:
        rings = []
        for ring in polygon:
            lon, lat = np.array(ring).T
            x, y = albers(lon, lat, lon0, lat0, par1, par2)
            rings.append(np.column_stack([x * scale, y * scale]))
        projected.append(rings)
    outlines[state] = projected


def extent(states):
    pts = np.vstack([ring for s in states for polygon in outlines[s] for ring in polygon])
    return pts.min(axis=0), pts.max(axis=0)


# Insets sit in the lower left, under California and Arizona, as on a standard US composite map
conus = [s for s in df[STATE] if s not in PROJECTIONS]
(c_min, c_max), (ak_min, ak_max), (hi_min, hi_max) = extent(conus), extent(["Alaska"]), extent(["Hawaii"])
shift = {
    "Alaska": c_min + [0.0, 0.0] - ak_min,
    "Hawaii": np.array([c_min[0] + (ak_max[0] - ak_min[0]) + 0.04, c_min[1]]) - hi_min,
}
for state, move in shift.items():
    outlines[state] = [[ring + move for ring in polygon] for polygon in outlines[state]]

# Fit all outlines to the frame (pixels), keeping a margin for circles that drift outwards
(all_min, all_max) = extent(list(df[STATE]))
MARGIN = 120
px_per_unit = min(
    (FRAME_W - 2 * MARGIN) / (all_max[0] - all_min[0]), (FRAME_H - 2 * MARGIN) / (all_max[1] - all_min[1])
)
offset = np.array([FRAME_W, FRAME_H]) / 2 - (all_min + all_max) / 2 * px_per_unit
outlines = {
    s: [[ring * px_per_unit + offset for ring in polygon] for polygon in polys] for s, polys in outlines.items()
}


# Home position: centroid of each state's largest ring
def shoelace(ring):
    """Cross terms x_i*y_(i+1) - x_(i+1)*y_i of a closed ring; their sum is twice the signed area."""
    nxt = np.roll(ring, -1, axis=0)
    return ring[:, 0] * nxt[:, 1] - nxt[:, 0] * ring[:, 1]


home = []
for state in df[STATE]:
    ring = max((polygon[0] for polygon in outlines[state]), key=lambda r: abs(shoelace(r).sum()))
    cross = shoelace(ring)
    home.append(((ring + np.roll(ring, -1, axis=0)) * cross[:, None]).sum(axis=0) / (3 * cross.sum()))
home = np.array(home)

# Dorling layout: circles start at their state's centroid, relax apart, and stay close to home
radius = SIZE_PER_ROOT * np.sqrt(df[POPULATION].to_numpy())
pos = home.copy()
for _ in range(600):
    delta = pos[:, None, :] - pos[None, :, :]
    dist = np.linalg.norm(delta, axis=2) + np.eye(len(pos))
    overlap = np.clip(radius[:, None] + radius[None, :] + GAP - dist, 0, None) * (1 - np.eye(len(pos)))
    pos += (delta / dist[:, :, None] * overlap[:, :, None]).sum(axis=1) * 0.25
    pos += (home - pos) * 0.01
    pos = np.clip(pos, radius[:, None] + 10, np.array([FRAME_W, FRAME_H]) - radius[:, None] - 10)

# Colors: Imprint sequential marks ramp over population
min_pop, max_pop = df[POPULATION].min(), df[POPULATION].max()
IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]
fills = [IMPRINT_SEQ256[round((v - min_pop) / (max_pop - min_pop) * 255)] for v in df[POPULATION]]
label_ink = [max((INK, PAGE_BG), key=lambda c: contrast(c, f)) for f in fills]
rank = df[POPULATION].rank(ascending=False, method="first")
focal = (rank <= FOCAL_COUNT).to_numpy()

source = ColumnDataSource(
    {
        "x": pos[:, 0],
        "y": pos[:, 1],
        "diameter": radius * 2,
        "population": df[POPULATION],
        "state": df[STATE],
        "abbr": [a if r >= LABEL_MIN_RADIUS else "" for a, r in zip(df[ABBR], radius, strict=True)],
        "fill": fills,
        "ink": label_ink,
        "stroke": [INK if f else PAGE_BG for f in focal],
        "stroke_width": [5.0 if f else 1.5 for f in focal],
        "pop_label": [f"{v:.1f}M" for v in df[POPULATION]],
    }
)
outline_source = ColumnDataSource(
    {
        "xs": [[[ring[:, 0] for ring in polygon] for polygon in outlines[s]] for s in df[STATE]],
        "ys": [[[ring[:, 1] for ring in polygon] for polygon in outlines[s]] for s in df[STATE]],
    }
)
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=min_pop, high=max_pop)

# Title fontsize scaled by character count (floor 34pt)
title_str = "cartogram-area-distortion · python · bokeh · anyplot.ai"
title_fontsize = max(34, round(50 * (67 / len(title_str) if len(title_str) > 67 else 1.0)))

# Figure — 3200×1800 landscape; toolbar_location=None prevents extra height in PNG
p = figure(
    frame_width=FRAME_W,
    frame_height=FRAME_H,
    title=title_str,
    x_range=Range1d(0, FRAME_W),
    y_range=Range1d(0, FRAME_H),
    toolbar_location=None,
    tools="",
    min_border_bottom=30,
    min_border_left=30,
    min_border_top=40,
    min_border_right=30,
)
p.add_layout(
    Title(
        text=(
            f"Circle area ∝ population — {df.loc[df[POPULATION].idxmax(), STATE]} ({max_pop:.0f}M) "
            f"dwarfs {df.loc[df[POPULATION].idxmin(), STATE]} ({min_pop:.1f}M) by {max_pop / min_pop:.0f}×"
        ),
        text_font_size="30pt",
        text_font_style="italic",
        text_color=INK_MUTED,
    ),
    "above",
)

# Reference geography: original state outlines
p.multi_polygons(
    xs="xs", ys="ys", source=outline_source, fill_color=None, line_color=INK_SOFT, line_width=2.5, line_alpha=0.65
)

# Cartogram circles: area ∝ population, Imprint ramp reinforces the size variable
circles = p.scatter(
    x="x",
    y="y",
    size="diameter",
    source=source,
    fill_color=transform("population", color_mapper),
    fill_alpha=0.92,
    line_color="stroke",
    line_width="stroke_width",
)
p.add_tools(HoverTool(renderers=[circles], tooltips=[("State", "@state"), ("Population", "@pop_label")]))

# State abbreviations on the circles, inked for contrast against each fill
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="abbr",
        source=source,
        text_font_size="26pt",
        text_font_style="bold",
        text_align="center",
        text_baseline="middle",
        text_color="ink",
    )
)

# Size legend: a column at the right edge, circles drawn at the same scale as the data
legend_values = [5.0, 10.0, 20.0]
legend_x = FRAME_W - 135
cursor = 40.0
for v in legend_values:
    r = SIZE_PER_ROOT * np.sqrt(v)
    fill = IMPRINT_SEQ256[round((v - min_pop) / (max_pop - min_pop) * 255)]
    p.scatter(
        x=[legend_x], y=[cursor + r], size=2 * r, fill_color=fill, fill_alpha=0.92, line_color=PAGE_BG, line_width=1.5
    )
    p.add_layout(
        Label(
            x=legend_x,
            y=cursor + r,
            text=f"{v:.0f}M",
            text_font_size="26pt",
            text_font_style="bold",
            text_color=max((INK, PAGE_BG), key=lambda c: contrast(c, fill)),
            text_align="center",
            text_baseline="middle",
        )
    )
    cursor += 2 * r + 24
p.add_layout(
    Label(
        x=legend_x - 120,
        y=cursor + 10,
        text="Circle area =\npopulation",
        text_font_size="26pt",
        text_font_style="bold",
        text_color=INK_SOFT,
    )
)
p.add_layout(
    Label(
        x=legend_x - 120,
        y=cursor + 140,
        text="Gray outlines =\ngeographic area",
        text_font_size="24pt",
        text_font_style="italic",
        text_color=INK_MUTED,
    )
)

# Color bar
color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=BasicTicker(desired_num_ticks=6),
    label_standoff=20,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    title="Population (millions)",
    title_text_font_size="32pt",
    title_text_color=INK,
    width=70,
    padding=24,
    margin=20,
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
)
p.add_layout(color_bar, "right")

# Typography and chrome: a map, so the axes and grid are hidden
p.title.text_font_size = f"{title_fontsize}pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
p.axis.visible = False
p.grid.visible = False
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save interactive HTML then screenshot to PNG via headless Chrome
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
# Pin the viewport exactly via CDP (headless Chrome reserves a phantom title-bar height)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no white edge shows through the canvas border
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
