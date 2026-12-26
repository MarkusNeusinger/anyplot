"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import math
import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per feature type, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Density bands: one neutral ink, from a light wash to a denser tone, so the hues stay with the feature types
DENSITY_STOPS = [(0.0, PAGE_BG), (1.0, INK)]
DENSITY_FIRST, DENSITY_LAST = 0.10, 0.50  # share of ink in the lowest and the densest band


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
KAMB_SIGMA = 3  # Kamb counting: the circle holds sigma^2 / (N + sigma^2) of the net area
CONTOUR_STEP = 2  # density contour interval, in standard deviations above a uniform spread

# Columns: set these to your table's column names
STRIKE = "Strike (°)"  # role: strike
DIP = "Dip (°)"  # role: dip
DIP_DIRECTION = "Dip direction (°)"  # role: dip_direction
FEATURE_TYPE = "Feature type"  # role: feature_type

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
rng = np.random.default_rng(42)
strike = np.concatenate(
    [rng.normal(45, 12, 40) % 360, rng.normal(270, 15, 35) % 360, rng.normal(315, 10, 25) % 360]
)  # bedding, joints, faults
dip = np.concatenate(
    [rng.normal(35, 8, 40).clip(5, 85), rng.normal(75, 10, 35).clip(5, 89), rng.normal(60, 12, 25).clip(5, 89)]
)
df = pd.DataFrame(
    {
        STRIKE: strike,
        DIP: dip,
        DIP_DIRECTION: (strike + 90) % 360,
        FEATURE_TYPE: ["Bedding"] * 40 + ["Joints"] * 35 + ["Faults"] * 25,
    }
)

# Plot: reads only df and the constants above
R_NET = 1.0
types = list(df[FEATURE_TYPE].unique())
type_color = {t: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, t in enumerate(types)}


def project(trend_rad, off_vertical_rad):
    """Equal-area (Schmidt) position of a lower-hemisphere direction, from its trend and angle off the vertical."""
    r = R_NET * np.sqrt(2) * np.sin(off_vertical_rad / 2)
    return r * np.sin(trend_rad), r * np.cos(trend_rad)


# Poles: the normal to each plane trends opposite its dip direction and sits dip degrees off the vertical
strike_rad = np.radians(df[STRIKE].to_numpy())
dip_rad = np.radians(df[DIP].to_numpy())
pole_trend = np.radians(df[DIP_DIRECTION].to_numpy() + 180)
pole_x, pole_y = project(pole_trend, dip_rad)

# Great circles: a half turn from one end of the strike line through the dip direction, rim to rim
arc_xs, arc_ys = [], []
alpha = np.linspace(0, np.pi, 120)
for s, d in zip(strike_rad, dip_rad, strict=True):
    dd = s + np.pi / 2
    vx = np.cos(alpha) * np.sin(s) + np.sin(alpha) * np.sin(dd) * np.cos(d)
    vy = np.cos(alpha) * np.cos(s) + np.sin(alpha) * np.cos(dd) * np.cos(d)
    vz = -np.sin(alpha) * np.sin(d)
    gx, gy = project(np.arctan2(vx, vy), np.pi / 2 - np.arctan2(-vz, np.hypot(vx, vy)))
    arc_xs.append(gx)
    arc_ys.append(gy)

# Kamb density: count the poles inside a counting cap around every grid point, as standard deviations
# above the count expected from a uniform spread; the cap works on axes, so it wraps across the rim
n_poles = len(df)
cap_share = KAMB_SIGMA**2 / (n_poles + KAMB_SIGMA**2)
expected = n_poles * cap_share
spread = math.sqrt(n_poles * cap_share * (1 - cap_share))
grid_n = 260
axis = np.linspace(-R_NET, R_NET, grid_n)
gx_grid, gy_grid = np.meshgrid(axis, axis)
grid_r = np.hypot(gx_grid, gy_grid)
inside = grid_r <= R_NET
grid_off = 2 * np.arcsin(np.minimum(grid_r, R_NET) / (R_NET * np.sqrt(2)))
grid_dir = np.stack(
    [
        np.sin(grid_off) * np.sin(np.arctan2(gx_grid, gy_grid)),
        np.sin(grid_off) * np.cos(np.arctan2(gx_grid, gy_grid)),
        np.cos(grid_off),
    ],
    axis=-1,
)
pole_dir = np.stack(
    [np.sin(dip_rad) * np.sin(pole_trend), np.sin(dip_rad) * np.cos(pole_trend), np.cos(dip_rad)], axis=-1
)
counts = (np.abs(grid_dir @ pole_dir.T) >= 1 - cap_share).sum(axis=-1)
kamb = np.where(inside, (counts - expected) / spread, np.nan)
levels = np.arange(CONTOUR_STEP, np.nanmax(kamb) + CONTOUR_STEP, CONTOUR_STEP)
n_bands = len(levels) - 1
bands = [
    ramp_color(DENSITY_STOPS, DENSITY_FIRST + (DENSITY_LAST - DENSITY_FIRST) * k / max(n_bands - 1, 1))
    for k in range(n_bands)
]

p = figure(
    width=2400,
    height=2400,
    frame_width=2000,
    frame_height=2000,
    title="stereonet-equal-area · python · bokeh · anyplot.ai",
    x_range=(-1.30, 1.30),
    y_range=(-1.30, 1.30),
    tools="pan,wheel_zoom,reset,save",
    toolbar_location=None,
    min_border=200,
)

# Kamb density contours: filled bands plus contour lines, computed by bokeh
density = p.contour(
    gx_grid, gy_grid, kamb, levels, fill_color=bands, fill_alpha=1.0, line_color=INK_SOFT, line_alpha=0.8, line_width=1
)
color_bar = density.construct_color_bar(
    title="Kamb density (σ above uniform)",
    title_text_font_size="26pt",
    title_text_font_style="italic",
    title_text_color=INK_SOFT,
    major_label_text_font_size="24pt",
    major_label_text_color=INK_SOFT,
    label_standoff=14,
    width=42,
    height=480,
    padding=18,
    margin=18,
    location="bottom_left",
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.85,
    border_line_color=INK_SOFT,
    border_line_alpha=0.6,
    major_tick_line_color=INK_SOFT,
    major_tick_line_width=2,
)
p.add_layout(color_bar)

# Equal-area net grid: small circles at 10° dip intervals, subtle
theta = np.linspace(0, 2 * np.pi, 180)
for dip_angle in range(10, 90, 10):
    grid_circle_r = R_NET * np.sqrt(2) * np.sin(np.radians(dip_angle) / 2)
    p.line(
        grid_circle_r * np.cos(theta), grid_circle_r * np.sin(theta), line_color=INK, line_width=1.5, line_alpha=0.14
    )

# Net great circles every 30° of azimuth, subtle
for az_deg in range(0, 180, 30):
    az = np.radians(az_deg)
    vx = np.cos(alpha) * np.sin(az)
    vy = np.cos(alpha) * np.cos(az)
    vz = -np.sin(alpha)
    nx, ny = project(np.arctan2(vx, vy), np.pi / 2 - np.arctan2(-vz, np.hypot(vx, vy)))
    p.line(nx, ny, line_color=INK, line_width=1.5, line_alpha=0.14)

# Primitive circle
theta_circle = np.linspace(0, 2 * np.pi, 360)
p.line(R_NET * np.cos(theta_circle), R_NET * np.sin(theta_circle), line_color=INK, line_width=4)

# Tick marks every 10 degrees around the perimeter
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
            text_font_size="24pt",
            text_align="center",
            text_baseline="middle",
            text_color=INK_SOFT,
        )
    )

# Cardinal direction labels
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

# Great circles and poles by feature type
arc_renderers, pole_renderers = {}, {}
for ftype in types:
    idx = np.flatnonzero((df[FEATURE_TYPE] == ftype).to_numpy(dtype=bool, na_value=False))
    arc_renderers[ftype] = p.multi_line(
        [arc_xs[j] for j in idx], [arc_ys[j] for j in idx], line_color=type_color[ftype], line_width=2.4, line_alpha=0.4
    )
    source = ColumnDataSource(df.iloc[idx].assign(pole_x=pole_x[idx], pole_y=pole_y[idx]))
    pole_renderers[ftype] = p.scatter(
        "pole_x",
        "pole_y",
        source=source,
        size=24,
        color=type_color[ftype],
        line_color=PAGE_BG,
        line_width=2.5,
        alpha=0.95,
    )

p.add_tools(
    HoverTool(
        renderers=list(pole_renderers.values()),
        tooltips=[
            (FEATURE_TYPE, f"@{{{FEATURE_TYPE}}}"),
            (STRIKE, f"@{{{STRIKE}}}{{0.0}}"),
            (DIP, f"@{{{DIP}}}{{0.0}}"),
        ],
        point_policy="snap_to_data",
    )
)

# Interactive legend: click to hide a feature type's arcs and poles together
legend = Legend(
    items=[LegendItem(label=str(t), renderers=[arc_renderers[t], pole_renderers[t]]) for t in types],
    location="top_right",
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
        y=-1.295,
        text_baseline="bottom",
        text="Lower-hemisphere equal-area (Schmidt) projection · Click legend to toggle",
        text_font_size="27pt",
        text_align="center",
        text_color=INK_MUTED,
        text_font_style="italic",
    )
)

# Save: interactive HTML plus a headless-Chrome screenshot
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
# Pin the viewport exactly: headless Chrome reserves a phantom title bar otherwise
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
