""" anyplot.ai
map-projections: World Map with Different Projections
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 91/100 | Updated: 2027-01-02
"""

import json
import os
import sys
import time
import urllib.request
from pathlib import Path


# Prevent this file (bokeh.py) from shadowing the installed bokeh package
_this_dir = os.path.dirname(os.path.abspath(__file__))
if _this_dir in sys.path:
    sys.path.remove(_this_dir)

import numpy as np
from bokeh.io import output_file, save
from bokeh.layouts import column, row
from bokeh.models import ColumnDataSource, Div, HoverTool, Range1d, Spacer
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 carries the Tissot indicatrices
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
W, H = 3200, 1800  # canvas in pixels
TISSOT_RADIUS = 8  # angular radius of every Tissot circle on the globe, in degrees
TISSOT_LATS = [-60, -30, 0, 30, 60]
TISSOT_LONS = [-135, -45, 45, 135]  # leaves the 90°W, 0° and 90°E labels on the equator free
GRATICULE_STEP = 30
MERCATOR_CUT = 85  # Mercator stops near the poles, where y runs to infinity
MAP_H = 680  # height of every map in pixels; the width follows from the projection
PAD_LEFT, PAD_RIGHT, PAD_V = 125, 25, 20  # room around each map for the latitude labels
BORDER = 12  # bokeh border around every frame
PROJECTIONS = [
    ("equirectangular", "Equirectangular (Plate Carrée)"),
    ("mercator", "Mercator (conformal)"),
    ("sinusoidal", "Sinusoidal (equal-area)"),
    ("mollweide", "Mollweide (equal-area)"),
]
CRIMEA_POINT = (34.3, 45.3)  # lon, lat inside the part that Natural Earth files under Russia


def project(kind, lon_deg, lat_deg):
    """Forward map projection of longitude and latitude in degrees; returns x, y on the unit sphere."""
    lam = np.radians(np.asarray(lon_deg, dtype=float))
    phi = np.radians(np.asarray(lat_deg, dtype=float))
    if kind == "equirectangular":
        return lam, phi
    if kind == "mercator":
        phi = np.clip(phi, -np.radians(MERCATOR_CUT), np.radians(MERCATOR_CUT))
        return lam, np.log(np.tan(np.pi / 4 + phi / 2))
    if kind == "sinusoidal":
        return lam * np.cos(phi), phi
    theta = phi.copy()  # Mollweide: solve 2θ + sin 2θ = π sin φ by Newton's method
    for _ in range(40):
        theta = theta - (2 * theta + np.sin(2 * theta) - np.pi * np.sin(phi)) / (2 + 2 * np.cos(2 * theta) + 1e-12)
    return 2 * np.sqrt(2) / np.pi * lam * np.cos(theta), np.sqrt(2) * np.sin(theta)


# Data: Natural Earth 110m countries (public domain), outer ring of every part
NE_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
)
with urllib.request.urlopen(NE_URL, timeout=60) as resp:
    features = json.load(resp)["features"]

parts = {}  # country name -> list of outer rings, each a list of (lon, lat)
for feature in features:
    geometry = feature["geometry"]
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    parts[feature["properties"]["NAME"]] = [[tuple(pt) for pt in polygon[0]] for polygon in polygons]

# Crimea: Natural Earth files it as a part of Russia. Move it to Ukraine and merge the two rings,
# leaving out the stretch of vertices they share, so no border runs between them.
crimea = None
for ring in parts["Russia"]:
    inside = False
    for (x1, y1), (x2, y2) in zip(ring[:-1], ring[1:], strict=True):
        if (y1 > CRIMEA_POINT[1]) != (y2 > CRIMEA_POINT[1]):
            if CRIMEA_POINT[0] < x1 + (CRIMEA_POINT[1] - y1) / (y2 - y1) * (x2 - x1):
                inside = not inside
    if inside:
        crimea = ring
parts["Russia"] = [ring for ring in parts["Russia"] if ring is not crimea]
ukraine = parts["Ukraine"][0]
shared = set(ukraine) & set(crimea)
u_first = min(i for i, pt in enumerate(ukraine) if pt in shared)
u_last = max(i for i, pt in enumerate(ukraine) if pt in shared)
c_open = crimea[:-1]
c_outer = [i for i, pt in enumerate(c_open) if pt not in shared]
if c_open[c_outer[0] - 1] != ukraine[u_first]:
    c_outer = c_outer[::-1]
parts["Ukraine"] = [ukraine[: u_first + 1] + [c_open[i] for i in c_outer] + ukraine[u_last:]]

country_names = [name for name, rings in parts.items() for _ in rings]
country_rings = [ring for rings in parts.values() for ring in rings]

# Tissot indicatrices: the true circle of TISSOT_RADIUS degrees around each center, as points on the globe
bearing = np.linspace(0, 2 * np.pi, 73)
dist = np.radians(TISSOT_RADIUS)
tissot_lon, tissot_lat, tissot_label = [], [], []
for lat_c in TISSOT_LATS:
    for lon_c in TISSOT_LONS:
        phi1, lam1 = np.radians(lat_c), np.radians(lon_c)
        phi2 = np.arcsin(np.sin(phi1) * np.cos(dist) + np.cos(phi1) * np.sin(dist) * np.cos(bearing))
        lam2 = lam1 + np.arctan2(
            np.sin(bearing) * np.sin(dist) * np.cos(phi1), np.cos(dist) - np.sin(phi1) * np.sin(phi2)
        )
        tissot_lon.append(np.degrees(lam2))
        tissot_lat.append(np.degrees(phi2))
        tissot_label.append(
            f"{abs(lat_c)}°{'N' if lat_c > 0 else 'S' if lat_c < 0 else ''}, {abs(lon_c)}°{'E' if lon_c > 0 else 'W'}"
        )

meridians = list(range(-180 + GRATICULE_STEP, 180, GRATICULE_STEP))
parallels = list(range(-90 + GRATICULE_STEP, 90, GRATICULE_STEP))
LAT_LABELS = [60, 30, 0, -30, -60]
LON_LABELS = [-90, 0, 90]


def degree_text(value, positive, negative):
    """A coordinate as text: 90°W, 0°, 30°N."""
    return f"{abs(value)}°{positive if value > 0 else negative if value < 0 else ''}"


# Plot
panels = []
for kind, panel_title in PROJECTIONS:
    cut = MERCATOR_CUT if kind == "mercator" else 90
    x_lo, x_hi = project(kind, [-180, 180], [0, 0])[0]
    y_lo, y_hi = project(kind, [0, 0], [-cut, cut])[1]
    scale = MAP_H / (y_hi - y_lo)  # pixels per projected unit, the same along x and y
    frame_w = round((x_hi - x_lo) * scale) + PAD_LEFT + PAD_RIGHT
    frame_h = MAP_H + 2 * PAD_V

    p = figure(
        frame_width=frame_w,
        frame_height=frame_h,
        x_range=Range1d(x_lo - PAD_LEFT / scale, x_hi + PAD_RIGHT / scale),
        y_range=Range1d(y_lo - PAD_V / scale, y_hi + PAD_V / scale),
        title=panel_title,
        toolbar_location=None,
        min_border_left=BORDER,
        min_border_right=BORDER,
        min_border_top=BORDER,
        min_border_bottom=BORDER,
    )
    p.background_fill_color = PAGE_BG
    p.border_fill_color = PAGE_BG
    p.outline_line_color = None
    p.title.text_color = INK
    p.title.text_font_size = "34pt"
    p.title.text_font_style = "bold"
    p.title.align = "center"
    p.xaxis.visible = False
    p.yaxis.visible = False
    p.xgrid.visible = False
    p.ygrid.visible = False

    # Land: every country part through the projection
    land_xy = [project(kind, np.array(ring)[:, 0], np.array(ring)[:, 1]) for ring in country_rings]
    land = p.patches(
        xs="xs",
        ys="ys",
        source=ColumnDataSource(
            {"xs": [xy[0] for xy in land_xy], "ys": [xy[1] for xy in land_xy], "name": country_names}
        ),
        fill_color=INK_SOFT,
        fill_alpha=0.2,
        line_color=INK_SOFT,
        line_width=1.2,
        line_alpha=0.7,
    )

    # Graticule: meridians and parallels through the same projection
    lat_run = np.linspace(-cut, cut, 200)
    lon_run = np.linspace(-180, 180, 400)
    grat_xy = [project(kind, np.full_like(lat_run, lon), lat_run) for lon in meridians]
    grat_xy += [project(kind, lon_run, np.full_like(lon_run, lat)) for lat in parallels]
    grat_names = [f"Meridian {degree_text(lon, 'E', 'W')}" for lon in meridians]
    grat_names += [f"Parallel {degree_text(lat, 'N', 'S')}" for lat in parallels]
    graticule = p.multi_line(
        xs="xs",
        ys="ys",
        source=ColumnDataSource({"xs": [xy[0] for xy in grat_xy], "ys": [xy[1] for xy in grat_xy], "name": grat_names}),
        line_color=INK_SOFT,
        line_width=1,
        line_alpha=0.35,
    )

    # Outline of the map: the ±180° meridians and the bounding parallels
    edge_xy = [project(kind, np.full_like(lat_run, lon), lat_run) for lon in (-180, 180)]
    edge_xy += [project(kind, lon_run, np.full_like(lon_run, lat)) for lat in (-cut, cut)]
    p.multi_line(
        xs=[xy[0] for xy in edge_xy], ys=[xy[1] for xy in edge_xy], line_color=INK_SOFT, line_width=3, line_alpha=0.9
    )

    # Tissot indicatrices
    tissot_xy = [project(kind, lon, lat) for lon, lat in zip(tissot_lon, tissot_lat, strict=True)]
    tissot = p.patches(
        xs="xs",
        ys="ys",
        source=ColumnDataSource(
            {"xs": [xy[0] for xy in tissot_xy], "ys": [xy[1] for xy in tissot_xy], "name": tissot_label}
        ),
        fill_color=BRAND,
        fill_alpha=0.3,
        line_color=BRAND,
        line_width=3,
    )

    # Latitude labels at the western end of each parallel, longitude labels on the equator at their meridians
    lat_x, lat_y = project(kind, np.full(len(LAT_LABELS), -180), LAT_LABELS)
    p.text(
        x=lat_x,
        y=lat_y,
        text=[degree_text(lat, "N", "S") for lat in LAT_LABELS],
        x_offset=-12,
        text_color=INK_SOFT,
        text_font_size="30pt",
        text_align="right",
        text_baseline="middle",
    )
    lon_x, lon_y = project(kind, LON_LABELS, np.zeros(len(LON_LABELS)))
    p.text(
        x=lon_x,
        y=lon_y,
        text=[degree_text(lon, "E", "W") for lon in LON_LABELS],
        text_color=INK,
        text_font_size="30pt",
        text_align="center",
        text_baseline="middle",
        background_fill_color=PAGE_BG,
        background_fill_alpha=0.85,
    )

    p.add_tools(
        HoverTool(renderers=[land], tooltips=[("Country", "@name")]),
        HoverTool(renderers=[graticule], tooltips=[("Graticule", "@name")]),
        HoverTool(renderers=[tissot], tooltips=[("Tissot circle, 8° on the globe, at", "@name")]),
    )
    panels.append(p)

# One legend for all four maps, in the free space beside the Mercator map
panel_widths = [p.frame_width + 2 * BORDER for p in panels]
row_b_width = panel_widths[2] + panel_widths[3]
side = (W - row_b_width) // 2
legend_w = W - 2 * side - panel_widths[0] - panel_widths[1]
legend_fig = figure(
    frame_width=legend_w - 2 * BORDER,
    frame_height=panels[0].frame_height,
    x_range=Range1d(10, 11),
    y_range=Range1d(10, 11),
    toolbar_location=None,
    min_border=BORDER,
)
legend_fig.background_fill_color = PAGE_BG
legend_fig.border_fill_color = PAGE_BG
legend_fig.outline_line_color = None
legend_fig.xaxis.visible = False
legend_fig.yaxis.visible = False
legend_fig.xgrid.visible = False
legend_fig.ygrid.visible = False
legend_fig.patch(
    x=[0, 1, 1],
    y=[0, 0, 1],
    fill_color=INK_SOFT,
    fill_alpha=0.2,
    line_color=INK_SOFT,
    line_alpha=0.7,
    line_width=1.2,
    legend_label="Land and country borders",
)
legend_fig.line(
    x=[0, 1],
    y=[0, 1],
    line_color=INK_SOFT,
    line_width=1,
    line_alpha=0.35,
    legend_label=f"Graticule, every {GRATICULE_STEP}°",
)
legend_fig.patch(
    x=[0, 1, 1],
    y=[0, 0, 1],
    fill_color=BRAND,
    fill_alpha=0.3,
    line_color=BRAND,
    line_width=3,
    legend_label=f"Tissot circle ({TISSOT_RADIUS}° on the globe)",
)
legend_fig.legend.location = "center"
legend_fig.legend.label_text_font_size = "30pt"
legend_fig.legend.label_text_color = INK_SOFT
legend_fig.legend.glyph_width = 70
legend_fig.legend.glyph_height = 44
legend_fig.legend.label_standoff = 16
legend_fig.legend.spacing = 18
legend_fig.legend.padding = 24
legend_fig.legend.background_fill_color = ELEVATED_BG
legend_fig.legend.border_line_color = INK_SOFT
legend_fig.legend.border_line_width = 2

title_div = Div(
    text=(
        f"<style>body,html{{background:{PAGE_BG};margin:0;padding:0;}}</style>"
        f"<div style='background:{PAGE_BG};text-align:center;padding:14px 0 6px 0;width:{W}px;"
        f"font-family:sans-serif;'>"
        f"<span style='font-size:50pt;font-weight:bold;color:{INK};'>"
        f"map-projections · python · bokeh · anyplot.ai</span><br>"
        f"<span style='font-size:28pt;color:{INK_SOFT};'>"
        f"Tissot circles reveal distortion: their size shows area error, their shape shows angular error.</span></div>"
    ),
    width=W,
)

row_a = row(Spacer(width=side), panels[0], panels[1], legend_fig, spacing=0)
row_b = row(Spacer(width=side), panels[2], panels[3], spacing=0)
layout = column(title_div, row_a, row_b, spacing=0)

# Save
output_file(f"plot-{THEME}.html")
save(layout)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H + 200}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H + 200)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
