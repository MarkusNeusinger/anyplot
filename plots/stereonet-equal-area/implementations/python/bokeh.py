"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: bokeh 3.9.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-16
"""

import os
import sys


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, Legend, LegendItem, LinearColorMapper
from bokeh.plotting import figure
from scipy.ndimage import gaussian_filter
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (fields: colored cells fill the net), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
R_NET = 1.0  # radius of the primitive circle
SIGMA_STEP = 2.0  # Kamb contour interval, in standard deviations above a uniform distribution
KAMB_SIGMA = 3.0  # Kamb counting-circle significance parameter


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def schmidt_radius(plunge):
    """Distance from the net center of a lower-hemisphere line with this plunge (radians), equal-area."""
    return R_NET * np.sqrt(2) * np.sin((np.pi / 2 - plunge) / 2)


# Columns: set these to your table's column names
STRIKE = "Strike (°)"  # role: strike
DIP = "Dip (°)"  # role: dip
DIP_DIRECTION = "Dip direction (°)"  # role: dip_direction
FEATURE_TYPE = "Feature type"  # role: feature_type

# Data: replace this block with your own table, for example df = pd.read_csv("field_measurements.csv")
# Synthetic structural geology measurements: bedding, joints and faults
np.random.seed(42)
bedding_strike = np.random.normal(45, 12, 40) % 360  # consistent NE strike, moderate dip
bedding_dip = np.random.normal(35, 8, 40).clip(5, 85)
joints_strike = np.random.normal(270, 15, 35) % 360  # roughly E-W strike, steep dip
joints_dip = np.random.normal(75, 10, 35).clip(5, 89)
faults_strike = np.random.normal(315, 10, 25) % 360  # NW strike, moderate-steep dip
faults_dip = np.random.normal(60, 12, 25).clip(5, 89)
strikes = np.concatenate([bedding_strike, joints_strike, faults_strike])
df = pd.DataFrame(
    {
        STRIKE: strikes,
        DIP: np.concatenate([bedding_dip, joints_dip, faults_dip]),
        DIP_DIRECTION: (strikes + 90) % 360,
        FEATURE_TYPE: ["Bedding"] * 40 + ["Joints"] * 35 + ["Faults"] * 25,
    }
)

# Plot: reads only df and the constants above
types = list(df[FEATURE_TYPE].unique())
colors_map = {t: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, t in enumerate(types)}

# Poles: the normal to each plane plunges (90 - dip) toward the direction opposite the dip direction
pole_trend = np.radians((df[DIP_DIRECTION].to_numpy() + 180) % 360)
pole_plunge = np.radians(90.0 - df[DIP].to_numpy())
pole_r = schmidt_radius(pole_plunge)
df["pole_x"] = pole_r * np.sin(pole_trend)
df["pole_y"] = pole_r * np.cos(pole_trend)

# Great circle of each plane, from one end of its strike to the other
gc_xs, gc_ys = [], []
alpha = np.linspace(0, np.pi, 120)
for strike, dip in zip(np.radians(df[STRIKE]), np.radians(df[DIP]), strict=True):
    sx, sy = np.sin(strike), np.cos(strike)
    dx = np.sin(strike + np.pi / 2) * np.cos(dip)
    dy = np.cos(strike + np.pi / 2) * np.cos(dip)
    vx = np.cos(alpha) * sx + np.sin(alpha) * dx
    vy = np.cos(alpha) * sy + np.sin(alpha) * dy
    vz = -np.sin(alpha) * np.sin(dip)
    plunge = np.arctan2(-vz, np.hypot(vx, vy))
    r = schmidt_radius(plunge)
    gc_xs.append(r * np.sin(np.arctan2(vx, vy)))
    gc_ys.append(r * np.cos(np.arctan2(vx, vy)))

# Kamb density: count poles inside a counting circle around every grid point (axial data, so
# the antipode counts too), then express the excess over a uniform distribution in sigmas
n_poles = len(df)
grid_n = 500
axis = np.linspace(-R_NET, R_NET, grid_n)
gx_grid, gy_grid = np.meshgrid(axis, axis)
inside = np.hypot(gx_grid, gy_grid) <= R_NET


def unit_vectors(x, y):
    """Unit vectors on the lower hemisphere for net coordinates (equal-area inverse)."""
    rho = np.clip(np.hypot(x, y) / (R_NET * np.sqrt(2)), 0, 1)
    colat = 2 * np.arcsin(rho)
    azim = np.arctan2(x, y)
    return np.stack([np.sin(colat) * np.sin(azim), np.sin(colat) * np.cos(azim), -np.cos(colat)], axis=-1)


area_share = KAMB_SIGMA**2 / (n_poles + KAMB_SIGMA**2)
counting_radius = np.arccos(1 - 2 * area_share)
pole_vecs = unit_vectors(df["pole_x"].to_numpy(), df["pole_y"].to_numpy())
grid_vecs = unit_vectors(gx_grid, gy_grid)
cosines = np.abs(grid_vecs.reshape(-1, 3) @ pole_vecs.T)
counts = (cosines >= np.cos(counting_radius)).sum(axis=1).reshape(grid_n, grid_n)
expected = n_poles * area_share
kamb = (counts - expected) / np.sqrt(n_poles * area_share * (1 - area_share))
kamb = gaussian_filter(kamb, sigma=4)
kamb[~inside] = np.nan
kamb_max = np.nanmax(kamb)

# Density field as an RGBA raster, colored along the Imprint sequential ramp
img = np.zeros((grid_n, grid_n), dtype=np.uint32)
view = img.view(dtype=np.uint8).reshape((grid_n, grid_n, 4))
visible = inside & (kamb > SIGMA_STEP)
t_norm = np.clip(np.where(visible, kamb, 0.0) / kamb_max, 0, 1)
ramp_lut = np.array([[int(ramp_color(SEQ_FIELDS, k / 255)[i : i + 2], 16) for i in (1, 3, 5)] for k in range(256)])
view[visible, :3] = ramp_lut[(t_norm[visible] * 255).astype(int)].astype(np.uint8)
view[visible, 3] = 255
ramp256 = [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in ramp_lut]

# Kamb contour lines every SIGMA_STEP sigmas: pixels where the sigma band changes, drawn in page ink
# so they differ from the feature colors
band = np.floor(np.clip(np.nan_to_num(kamb, nan=0.0), 0, None) / SIGMA_STEP)
edge = np.zeros(band.shape, dtype=bool)
edge[:, :-1] |= band[:, :-1] != band[:, 1:]
edge[:-1, :] |= band[:-1, :] != band[1:, :]
edge = edge & inside & (band > 0)
view[edge, :3] = [int(INK[i : i + 2], 16) for i in (1, 3, 5)]
view[edge, 3] = 235

p = figure(
    width=2400,
    height=2400,
    title="stereonet-equal-area · python · bokeh · anyplot.ai",
    x_range=(-1.36, 1.36),
    y_range=(-1.40, 1.42),
    tools="pan,wheel_zoom,reset,save",
    toolbar_location=None,
    match_aspect=True,
    min_border=20,
)

# Density heatmap as Bokeh image_rgba (distinctive Bokeh raster overlay)
p.image_rgba(image=[img], x=-R_NET, y=-R_NET, dw=2 * R_NET, dh=2 * R_NET, level="image")

# Density colorbar, inset into the empty bottom-left corner
color_mapper = LinearColorMapper(palette=ramp256, low=0.0, high=float(kamb_max))
color_bar = ColorBar(
    color_mapper=color_mapper,
    location="bottom_left",
    orientation="vertical",
    title="Kamb density (σ)",
    title_text_font_size="26pt",
    title_text_font_style="italic",
    title_text_color=INK_SOFT,
    major_label_text_font_size="24pt",
    major_label_text_color=INK_SOFT,
    label_standoff=14,
    width=42,
    height=620,
    padding=18,
    margin=18,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.85,
    border_line_color=INK_SOFT,
    border_line_alpha=0.6,
    major_tick_line_color=INK_SOFT,
    major_tick_line_width=2,
)
p.add_layout(color_bar)

# Equal-area net grid: small circles at 10° dip intervals, great circles every 30° azimuth
theta = np.linspace(0, 2 * np.pi, 180)
for dip_angle in range(10, 90, 10):
    grid_r = schmidt_radius(np.pi / 2 - np.radians(dip_angle))
    p.line(grid_r * np.cos(theta), grid_r * np.sin(theta), line_color=INK, line_width=1.5, line_alpha=0.14)

for az_deg in range(0, 180, 30):
    az = np.radians(az_deg)
    vx = np.cos(alpha) * np.sin(az)
    vy = np.cos(alpha) * np.cos(az)
    plunge = np.arctan2(np.sin(alpha), np.hypot(vx, vy))
    r = schmidt_radius(plunge)
    p.line(
        r * np.sin(np.arctan2(vx, vy)), r * np.cos(np.arctan2(vx, vy)), line_color=INK, line_width=1.5, line_alpha=0.14
    )

# Primitive circle and tick marks every 10 degrees around the perimeter
p.line(R_NET * np.cos(theta), R_NET * np.sin(theta), line_color=INK, line_width=4)
for deg in range(0, 360, 10):
    rad = np.radians(deg)
    tick_len = 0.06 if deg % 30 == 0 else 0.04
    lw = 4 if deg % 90 == 0 else (3 if deg % 30 == 0 else 2)
    p.line(
        [(1.0 - tick_len) * R_NET * np.sin(rad), 1.04 * R_NET * np.sin(rad)],
        [(1.0 - tick_len) * R_NET * np.cos(rad), 1.04 * R_NET * np.cos(rad)],
        line_color=INK,
        line_width=lw,
    )

# Degree labels every 30 degrees (cardinals are labelled separately)
for deg in range(0, 360, 30):
    if deg % 90 == 0:
        continue
    rad = np.radians(deg)
    p.add_layout(
        Label(
            x=1.13 * R_NET * np.sin(rad),
            y=1.13 * R_NET * np.cos(rad),
            text=f"{deg}°",
            text_font_size="22pt",
            text_align="center",
            text_baseline="middle",
            text_color=INK_SOFT,
        )
    )

for deg, label in [(0, "N"), (90, "E"), (180, "S"), (270, "W")]:
    rad = np.radians(deg)
    p.add_layout(
        Label(
            x=1.19 * R_NET * np.sin(rad),
            y=1.19 * R_NET * np.cos(rad),
            text=label,
            text_font_size="40pt" if label == "N" else "32pt",
            text_font_style="bold",
            text_align="center",
            text_baseline="middle",
            text_color=INK,
        )
    )

# Great circles by feature type
renderers_gc = {}
for ftype in types:
    idxs = np.flatnonzero(df[FEATURE_TYPE].eq(ftype).to_numpy(dtype=bool, na_value=False))
    renderers_gc[ftype] = p.multi_line(
        [gc_xs[j] for j in idxs],
        [gc_ys[j] for j in idxs],
        line_color=colors_map[ftype],
        line_width=2.4,
        line_alpha=0.42,
    )

# Poles by feature type, with hover
renderers_pole = {}
for ftype in types:
    rows = df[df[FEATURE_TYPE] == ftype].copy()
    rows[[STRIKE, DIP]] = rows[[STRIKE, DIP]].round(1)
    source = ColumnDataSource(rows)
    renderers_pole[ftype] = p.scatter(
        "pole_x",
        "pole_y",
        source=source,
        size=24,
        color=colors_map[ftype],
        line_color=PAGE_BG,
        line_width=2.5,
        alpha=0.95,
    )
p.add_tools(
    HoverTool(
        renderers=list(renderers_pole.values()),
        tooltips=[(FEATURE_TYPE, f"@{{{FEATURE_TYPE}}}"), (STRIKE, f"@{{{STRIKE}}}"), (DIP, f"@{{{DIP}}}")],
        point_policy="snap_to_data",
    )
)

# Interactive legend (click to hide/show a feature type)
legend = Legend(
    items=[LegendItem(label=str(t), renderers=[renderers_gc[t], renderers_pole[t]]) for t in types],
    location="top_right",
    title=FEATURE_TYPE,
    title_text_font_size="26pt",
    title_text_color=INK,
    label_text_font_size="26pt",
    label_text_color=INK_SOFT,
    glyph_height=40,
    glyph_width=40,
    spacing=16,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.92,
    border_line_color=INK_SOFT,
    border_line_alpha=0.6,
    border_line_width=2,
    padding=24,
    margin=20,
    click_policy="hide",
)
p.add_layout(legend)

# Style
p.title.text_font_size = "40pt"
p.title.align = "center"
p.title.text_color = INK
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

p.add_layout(
    Label(
        x=0,
        y=-1.31,
        text="Lower-hemisphere equal-area (Schmidt) projection · Click legend to toggle",
        text_font_size="27pt",
        text_align="center",
        text_color=INK_MUTED,
        text_font_style="italic",
    )
)

# Save: interactive HTML + headless-Chrome screenshot
output_file(f"plot-{THEME}.html")
save(p)

W, H = 2400, 2400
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
# Pin the viewport exactly: headless Chrome reserves a phantom title-bar height
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
