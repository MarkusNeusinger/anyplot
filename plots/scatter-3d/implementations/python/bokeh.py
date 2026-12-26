"""anyplot.ai
scatter-3d: 3D Scatter Plot
Library: bokeh 3.10.1 | Python 3.14.10
Quality: pending | Updated: 2026-11-09
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    ColorBar,
    ColumnDataSource,
    FixedTicker,
    HoverTool,
    Label,
    LinearColorMapper,
    NumeralTickFormatter,
    Range1d,
)
from bokeh.plotting import figure
from bokeh.resources import CDN
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (read from environment, default light)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
SHADOW = "#7A7A74"  # neutral gray of the floor shadows, the same in both themes

# Imprint sequential ramp for marks (colored points on the page), sampled at 256 even steps
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Constants: view angles, tick steps and the look of the box
ELEVATION = np.radians(25)
AZIMUTH = np.radians(45)
XY_STEP = 6  # base tick spacing of East and North, rescaled to the data by powers of ten
DEPTH_STEP = 5  # base tick spacing of Depth (counted downward from the surface)
COLOR_STEP = 0.2  # tick spacing of the color bar

# Columns: set these to your table's column names
X = "East (m)"  # role: x
Y = "North (m)"  # role: y
Z = "Depth (m)"  # role: z
SPEED = "Swimming speed (m/s)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("fish.csv")
# 250 invented fish circling in a round sea cage: a ring around an empty middle, spread over the water column
rng = np.random.default_rng(42)
n_fish = 250
angle = rng.uniform(0, 2 * np.pi, n_fish)
radius = np.clip(rng.normal(8.5, 1.0, n_fish), 6.0, 11.0)
depth = np.clip(rng.normal(7.5, 3.0, n_fish), 0.8, 14.2)
speed = 0.7 + 0.12 * (radius - 8.5) - 0.02 * (depth - 7.5) + rng.normal(0, 0.15, n_fish)
df = pd.DataFrame({X: radius * np.cos(angle), Y: radius * np.sin(angle), Z: depth, SPEED: np.clip(speed, 0.2, 1.2)})

# Plot: reads only df and the constants above
# Orthographic view as one matrix: rotate about z by the azimuth, tilt by the elevation
PROJ = np.array(
    [
        [np.cos(AZIMUTH), -np.sin(AZIMUTH), 0.0],
        [np.sin(AZIMUTH) * np.sin(ELEVATION), np.cos(AZIMUTH) * np.sin(ELEVATION), np.cos(ELEVATION)],
    ]
)
DEPTH_DIR = np.array([np.sin(AZIMUTH) * np.cos(ELEVATION), np.cos(AZIMUTH) * np.cos(ELEVATION), -np.sin(ELEVATION)])

# One scale on all axes: every length is metres divided by the same unit, the box half-width
xy_reach = np.nanmax(np.abs(df[[X, Y]].to_numpy(dtype=float)))
xy_step = XY_STEP * 10.0 ** math.floor(math.log10(xy_reach / XY_STEP))
depth_step = DEPTH_STEP * 10.0 ** math.floor(math.log10(np.nanmax(df[Z].to_numpy(dtype=float)) / DEPTH_STEP))
lim = math.ceil(xy_reach / xy_step) * xy_step  # East and North run from -lim to lim
dmax = math.ceil(np.nanmax(df[Z].to_numpy(dtype=float)) / depth_step) * depth_step  # Depth runs from 0 to dmax
bx = by = 1.0
bz = dmax / 2 / lim
half_depth = dmax / 2


def to_box(east, north, down):
    """Metres to box coordinates; z points up, so depth 0 sits at the top."""
    return np.column_stack([east / lim, north / lim, (half_depth - down) / lim])


normed = to_box(df[X].to_numpy(dtype=float), df[Y].to_numpy(dtype=float), df[Z].to_numpy(dtype=float))
screen_xy = normed @ PROJ.T
depth_axis = normed @ DEPTH_DIR

# Marks sorted back to front; nearer markers are larger
span = np.nanmax(depth_axis) - np.nanmin(depth_axis)
nearness = 1 - (depth_axis - np.nanmin(depth_axis)) / (span or 1.0)
marks = df.assign(px=screen_xy[:, 0], py=screen_xy[:, 1], size=22 + nearness * 20)
source = ColumnDataSource(marks.iloc[np.argsort(-depth_axis, kind="stable")])

# Shadows: each fish dropped straight down onto the floor
floor_xy = to_box(df[X].to_numpy(dtype=float), df[Y].to_numpy(dtype=float), np.full(len(df), dmax)) @ PROJ.T
shadow_source = ColumnDataSource({"px": floor_xy[:, 0], "py": floor_xy[:, 1]})

title = "Fish in a Sea Cage · scatter-3d · python · bokeh · anyplot.ai"
title_size = round(50 * min(1.0, 67 / len(title)))
p = figure(
    width=2400,
    height=2400,
    title=title,
    toolbar_location=None,
    tools="pan,wheel_zoom,box_zoom,reset,save",
    match_aspect=True,
    min_border_top=110,
    min_border_left=60,
    min_border_bottom=60,
    min_border_right=60,
)

# Tick values per axis and where they sit in box coordinates
xy_ticks = np.linspace(-lim, lim, round(2 * lim / xy_step) + 1)
depth_ticks = np.linspace(0, dmax, round(dmax / depth_step) + 1)

# Pane grids on the floor and the two back walls (the walls at max x and max y stand behind the markers)
floor_x = xy_ticks / lim
floor_z = (half_depth - depth_ticks) / lim
pane_segments = np.array(
    [s for t in floor_x for s in (((t, -by, -bz), (t, by, -bz)), ((t, by, -bz), (t, by, bz)))]
    + [s for t in floor_x for s in (((-bx, t, -bz), (bx, t, -bz)), ((bx, t, -bz), (bx, t, bz)))]
    + [s for t in floor_z for s in (((bx, -by, t), (bx, by, t)), ((-bx, by, t), (bx, by, t)))]
)
pane_xy = pane_segments @ PROJ.T
p.multi_line(xs=pane_xy[..., 0].tolist(), ys=pane_xy[..., 1].tolist(), line_color=INK, line_alpha=0.12, line_width=2)

# Box edges: only the three at the back, so no line crosses in front of a marker
edge_segments = np.array([((bx, by, -bz), (bx, by, bz)), ((-bx, by, bz), (bx, by, bz)), ((bx, -by, bz), (bx, by, bz))])
edge_xy = edge_segments @ PROJ.T
p.multi_line(
    xs=edge_xy[..., 0].tolist(), ys=edge_xy[..., 1].tolist(), line_color=INK_SOFT, line_alpha=0.45, line_width=3
)

# Floor shadows under the markers
p.scatter(x="px", y="py", size=18, source=shadow_source, fill_color=SHADOW, fill_alpha=0.3, line_color=None)

# Points: opaque, color carries the swimming speed on the marks ramp
c_lo = math.floor(np.nanmin(df[SPEED]) / COLOR_STEP + 1e-9) * COLOR_STEP
c_hi = math.ceil(np.nanmax(df[SPEED]) / COLOR_STEP - 1e-9) * COLOR_STEP
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=c_lo, high=c_hi)
points = p.scatter(
    x="px",
    y="py",
    size="size",
    source=source,
    fill_color={"field": SPEED, "transform": color_mapper},
    fill_alpha=1.0,
    line_color=PAGE_BG,
    line_width=1.5,
)
hover_html = (
    f"<div style='font-size:22pt; line-height:1.5; padding:6px'>"
    f"{X}: @{{{X}}}{{0.0}}<br>{Y}: @{{{Y}}}{{0.0}}<br>{Z}: @{{{Z}}}{{0.0}}<br>{SPEED}: @{{{SPEED}}}{{0.00}}</div>"
)
p.add_tools(HoverTool(renderers=[points], tooltips=hover_html))

# Axes along three edges: east and north on the floor, depth down the right-hand corner
axis_specs = (
    (X, (-bx, -by, -bz), (bx, -by, -bz), xy_ticks, -lim, lim),
    (Y, (-bx, -by, -bz), (-bx, by, -bz), xy_ticks, -lim, lim),
    (Z, (bx, -by, bz), (bx, -by, -bz), depth_ticks, 0, dmax),
)
TICK_OFFSET = 0.1
for col, corner_lo, corner_hi, tick_values, v0, v1 in axis_specs:
    start, end = np.array(corner_lo) @ PROJ.T, np.array(corner_hi) @ PROJ.T
    p.line([start[0], end[0]], [start[1], end[1]], line_color=INK_SOFT, line_width=5)

    direction = (end - start) / np.linalg.norm(end - start)
    perp = np.array([-direction[1], direction[0]])
    if perp @ (start + end) < 0:
        perp = -perp  # point away from the center of the box
    base = end - direction * 0.12
    arrow = [end, base + perp * 0.035, base - perp * 0.035]
    p.patch(x=[a[0] for a in arrow], y=[a[1] for a in arrow], fill_color=INK_SOFT, line_color=INK_SOFT)

    align = "center" if abs(perp[0]) < 0.25 else ("left" if perp[0] > 0 else "right")
    baseline = "middle" if abs(perp[1]) < 0.25 else ("top" if perp[1] < 0 else "bottom")
    for value in tick_values:
        tick = start + (end - start) * (value - v0) / (v1 - v0)
        p.add_layout(
            Label(
                x=tick[0] + perp[0] * TICK_OFFSET,
                y=tick[1] + perp[1] * TICK_OFFSET,
                text=f"{value:g}",
                text_font_size="28pt",
                text_color=INK_SOFT,
                text_align=align,
                text_baseline=baseline,
            )
        )

    # Axis title outside the box, parallel to its edge and kept upright
    mid = (start + end) / 2
    angle_rad = np.arctan2(direction[1], direction[0])
    if angle_rad > np.pi / 2 + 1e-6:
        angle_rad -= np.pi
    elif angle_rad <= -np.pi / 2 + 1e-6:
        angle_rad += np.pi
    p.add_layout(
        Label(
            x=mid[0] + perp[0] * 0.38,
            y=mid[1] + perp[1] * 0.38,
            text=col,
            text_font_size="40pt",
            text_font_style="bold",
            text_color=INK,
            text_align="center",
            text_baseline="middle",
            angle=float(angle_rad),
        )
    )

# Caption under the box: what marker size means
corners = np.array([(sx, sy, sz) for sx in (-bx, bx) for sy in (-by, by) for sz in (-bz, bz)]) @ PROJ.T
p.add_layout(
    Label(
        x=0,
        y=corners[:, 1].min() - 0.55,
        text="Larger markers are nearer",
        text_font_size="30pt",
        text_font_style="italic",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)

# Color bar labeled with the variable it encodes, round tick values
color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=FixedTicker(ticks=[round(float(t), 1) for t in np.arange(c_lo, c_hi + COLOR_STEP / 2, COLOR_STEP)]),
    formatter=NumeralTickFormatter(format="0.0"),
    width=50,
    title=SPEED,
    title_text_font_size="34pt",
    title_text_color=INK,
    title_text_font_style="normal",
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    bar_line_color=None,
    border_line_color=None,
    background_fill_color=PAGE_BG,
    title_standoff=24,
    margin=40,
    padding=20,
)
p.add_layout(color_bar, "right")

# Style: the 3D frame replaces the 2D axes and grid; no frame line around the plot
p.title.text_font_size = f"{title_size}pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.x_range = Range1d(corners[:, 0].min() - 0.45, corners[:, 0].max() + 0.45)
p.y_range = Range1d(corners[:, 1].min() - 0.68, corners[:, 1].max() + 0.3)

# Save HTML output
output_file(f"plot-{THEME}.html")
save(p, resources=CDN, title=title)

# Screenshot with headless Chrome for the PNG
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
