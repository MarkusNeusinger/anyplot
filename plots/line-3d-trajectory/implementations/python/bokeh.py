"""anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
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
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, LabelSet, LinearColorMapper
from bokeh.plotting import figure
from bokeh.resources import CDN
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (read from environment)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous ramp for marks (a line sits on the page): (position, hex) stops, low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]


def smoothstep(t):
    return t * t * (3 - 2 * t)


# Columns: set these to your table's column names
LENGTH = "Length (m)"  # role: x
WIDTH = "Width (m)"  # role: y
HEIGHT = "Height (m)"  # role: z
SPEED = "Speed (m/s)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("track.csv")
# A closed roller-coaster track built from its sections (chain lift, drop, vertical loop, helix, return leg
# with a hill, U-turn), resampled to 1,000 points at equal spacing
GAP = 15.3
t = np.linspace(0, 1, 200, endpoint=False)
lift = np.c_[40 + 46 * t, np.zeros(200), 3 + 40 * (0.6 * t + 0.4 * (t - np.sin(2 * np.pi * t) / (2 * np.pi)))]
drop = np.c_[86 + 44 * t, 12 * smoothstep(t), 43 - 40 * smoothstep(t)]
a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
loop = np.c_[130 + 11.9 * np.sin(a) + 4.1 * a, 12 + 9 * smoothstep(a / (2 * np.pi)), 3 + 11.9 * (1 - np.cos(a))]
run_x = 130 + 4.1 * 2 * np.pi
run = np.c_[run_x + GAP * np.linspace(0, 1, 50, endpoint=False), np.full(50, 21.0), np.full(50, 3.0)]
turns, radius, rise = 1.5, 22.0, 26.0
a = np.linspace(0, turns * 2 * np.pi, 750, endpoint=False)
share = a / (turns * 2 * np.pi)
cx = run_x + GAP
helix = np.c_[
    cx + radius * np.cos(a - np.pi / 2),
    21 + radius + radius * np.sin(a - np.pi / 2),
    3 + rise * (0.5 * share + 0.5 * smoothstep(share)),
]
u_x, u_r = 34.7, 32.5
leg = cx - u_x
u = np.linspace(0, 1, 500, endpoint=False)
d = u * (leg + np.pi * u_r)
a = np.pi / 2 + (d - leg) / u_r
back = np.c_[
    np.where(d < leg, cx - d, u_x + u_r * np.cos(a)),
    np.where(d < leg, 65.0, u_r + u_r * np.sin(a)),
    (3 + rise) + (3 - (3 + rise)) * smoothstep(u) + 6 * np.exp(-(((u - 0.4) / 0.12) ** 2)),
]
track = np.vstack([lift, drop, loop, run, helix, back, lift[:1]])
step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(track, axis=0), axis=1))]
at = np.linspace(0, step[-1], 1000, endpoint=False)
xyz = np.c_[[np.interp(at, step, track[:, k]) for k in range(3)]].T
# Fit the box: length 0 to 190, width 0 to 65 (station at the far wall), height 3 to 43
xyz[:, 1] = 65 - xyz[:, 1]
lo, hi = xyz.min(axis=0), xyz.max(axis=0)
xyz = (xyz - lo) / (hi - lo) * np.array([190, 65, 40]) + np.array([0, 0, 3])
# Chain lift at 3 m/s up to the crest, then the speed that the height gives, braking over the last 70 m
crest = int(np.argmax(xyz[:, 2]))
speed = np.sqrt(9 + 18 * (xyz[:, 2].max() - xyz[:, 2]))
speed[: crest + 1] = 3.0
speed = 3 + (speed - 3) * smoothstep(np.clip((step[-1] - at) / 70, 0, 1))
df = pd.DataFrame({LENGTH: xyz[:, 0], WIDTH: xyz[:, 1], HEIGHT: xyz[:, 2], SPEED: speed})

# Plot: reads only df and the constants above
# One oblique view with the same scale on all three axes (every column is a length in meters)
azim, elev = np.radians(22), np.radians(30)
proj = np.array(
    [[np.cos(azim), np.sin(azim) * np.sin(elev)], [-np.sin(azim), np.cos(azim) * np.sin(elev)], [0.0, np.cos(elev)]]
)
cols = [LENGTH, WIDTH, HEIGHT]
points = df[cols].to_numpy(float)
lo, hi = np.nanmin(points, axis=0), np.nanmax(points, axis=0)
span = hi - lo
screen = points @ proj

# Nice tick values per axis, in the data's own units
tick_values = []
for k in range(3):
    raw_step = span[k] / 4 or 1.0
    magnitude = 10 ** np.floor(np.log10(raw_step))
    nice = magnitude * next(m for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw_step)
    tick_values.append(np.arange(np.ceil(lo[k] / nice) * nice, hi[k] + nice * 1e-9, nice))


def corner(x, y, z):
    return np.array([x, y, z]) @ proj


# Box: floor and the two far walls (x high and y high) with a faint grid, drawn before the path
floor_z, wall_x, wall_y = lo[2], hi[0], hi[1]
faces = {
    "floor": [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2])],
    "back": [(lo[0], wall_y, lo[2]), (hi[0], wall_y, lo[2]), (hi[0], wall_y, hi[2]), (lo[0], wall_y, hi[2])],
    "side": [(wall_x, lo[1], lo[2]), (wall_x, hi[1], lo[2]), (wall_x, hi[1], hi[2]), (wall_x, lo[1], hi[2])],
}
face_xy = [np.array([corner(*c) for c in corners]) for corners in faces.values()]
grid = []
for xv in tick_values[0]:
    grid += [((xv, lo[1], floor_z), (xv, hi[1], floor_z)), ((xv, wall_y, lo[2]), (xv, wall_y, hi[2]))]
for yv in tick_values[1]:
    grid += [((lo[0], yv, floor_z), (hi[0], yv, floor_z)), ((wall_x, yv, lo[2]), (wall_x, yv, hi[2]))]
for zv in tick_values[2]:
    grid += [((lo[0], wall_y, zv), (hi[0], wall_y, zv)), ((wall_x, lo[1], zv), (wall_x, hi[1], zv))]
grid_xy = np.array([[corner(*a), corner(*b)] for a, b in grid])

title = "Roller Coaster · line-3d-trajectory · python · bokeh · anyplot.ai"
title_pt = round(50 * (67 / len(title) if len(title) > 67 else 1.0))

p = figure(
    width=3200,
    height=1800,
    title=title,
    toolbar_location=None,
    tools="pan,wheel_zoom,box_zoom,reset,save",
    match_aspect=True,
    min_border_top=110,
    min_border_bottom=40,
    min_border_left=40,
    min_border_right=40,
)
p.patches(
    xs=[f[:, 0] for f in face_xy],
    ys=[f[:, 1] for f in face_xy],
    fill_color=INK,
    fill_alpha=0.04,
    line_color=INK,
    line_alpha=0.22,
    line_width=2,
)
p.segment(
    x0=grid_xy[:, 0, 0],
    y0=grid_xy[:, 0, 1],
    x1=grid_xy[:, 1, 0],
    y1=grid_xy[:, 1, 1],
    line_color=INK,
    line_alpha=0.12,
    line_width=2,
)

# The path: consecutive segments, each in the ramp color of the speed at its start; opaque
data = ColumnDataSource(df.assign(px=screen[:, 0], py=screen[:, 1]))
segments = ColumnDataSource(
    {
        "x0": screen[:-1, 0],
        "y0": screen[:-1, 1],
        "x1": screen[1:, 0],
        "y1": screen[1:, 1],
        SPEED: df[SPEED].to_numpy(float)[:-1],
    }
)
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=df[SPEED].min(), high=df[SPEED].max())
p.segment(
    x0="x0",
    y0="y0",
    x1="x1",
    y1="y1",
    source=segments,
    line_color={"field": SPEED, "transform": color_mapper},
    line_width=8,
    line_cap="round",
)

# Hover: an invisible mark on every point reports the four quantities of that point, rounded
hover_marks = p.scatter(
    x="px",
    y="py",
    source=data,
    size=24,
    fill_color=INK,
    fill_alpha=0.0,
    line_color=None,
    hover_fill_color=INK,
    hover_alpha=0.35,
)
p.add_tools(
    HoverTool(
        renderers=[hover_marks],
        tooltips=[
            (LENGTH, f"@{{{LENGTH}}}{{0}}"),
            (WIDTH, f"@{{{WIDTH}}}{{0}}"),
            (HEIGHT, f"@{{{HEIGHT}}}{{0}}"),
            (SPEED, f"@{{{SPEED}}}{{0.0}}"),
        ],
    )
)

# Station: a small mark on the first point, its name set up and left of it on the empty wall
start = points[0]
p.scatter(
    x=[screen[0, 0]], y=[screen[0, 1]], marker="square", size=34, fill_color=INK, line_color=PAGE_BG, line_width=4
)
tag = start + span * np.array([-0.07, 0.0, 0.28])
tag_xy = tag @ proj
p.segment(x0=[screen[0, 0]], y0=[screen[0, 1]], x1=[tag_xy[0]], y1=[tag_xy[1]], line_color=INK_SOFT, line_width=3)
p.add_layout(
    Label(
        x=tag_xy[0],
        y=tag_xy[1],
        text="Station",
        text_font_size="36pt",
        text_color=INK,
        text_font_style="bold",
        text_align="right",
        text_baseline="bottom",
        x_offset=-6,
        y_offset=-6,
    )
)

# Axes on three edges of the box: length along the front edge, width along the right edge, height up the
# far-left edge; ticks and labels point away from the box
box_center = np.mean([corner(*c) for corners in faces.values() for c in corners], axis=0)
tick_len = 0.014 * float(np.ptp(screen[:, 0]))
axes = [
    (LENGTH, (lo[0], lo[1], lo[2]), 0, 0.0),
    (WIDTH, (hi[0], lo[1], lo[2]), 1, 0.0),
    (HEIGHT, (lo[0], hi[1], lo[2]), 2, np.pi / 2),
]
ticks = {"x0": [], "y0": [], "x1": [], "y1": [], "lx": [], "ly": [], "text": []}
for name, origin, k, title_angle in axes:
    start_3d = np.array(origin, float)
    end_3d = start_3d.copy()
    end_3d[k] = hi[k]
    a_xy, b_xy = start_3d @ proj, end_3d @ proj
    direction = (b_xy - a_xy) / np.linalg.norm(b_xy - a_xy)
    perp = np.array([-direction[1], direction[0]])
    if np.dot(perp, (a_xy + b_xy) / 2 - box_center) < 0:
        perp = -perp
    p.segment(x0=[a_xy[0]], y0=[a_xy[1]], x1=[b_xy[0]], y1=[b_xy[1]], line_color=INK_SOFT, line_width=4)
    for value in tick_values[k]:
        at_3d = start_3d.copy()
        at_3d[k] = value
        pos = at_3d @ proj
        ticks["x0"].append(pos[0])
        ticks["y0"].append(pos[1])
        ticks["x1"].append(pos[0] + tick_len * perp[0])
        ticks["y1"].append(pos[1] + tick_len * perp[1])
        ticks["lx"].append(pos[0] + 3.4 * tick_len * perp[0])
        ticks["ly"].append(pos[1] + 3.4 * tick_len * perp[1])
        ticks["text"].append(f"{value:g}")
    title_xy = (a_xy + b_xy) / 2 + 10.0 * tick_len * perp
    p.add_layout(
        Label(
            x=title_xy[0],
            y=title_xy[1],
            text=name,
            text_font_size="40pt",
            text_color=INK,
            text_font_style="bold",
            text_align="center",
            text_baseline="middle",
            angle=title_angle,
        )
    )
    ticks.setdefault("ext_x", []).append(title_xy[0])
    ticks.setdefault("ext_y", []).append(title_xy[1])

tick_source = ColumnDataSource({key: val for key, val in ticks.items() if not key.startswith("ext_")})
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", source=tick_source, line_color=INK_SOFT, line_width=3)
p.add_layout(
    LabelSet(
        x="lx",
        y="ly",
        text="text",
        source=tick_source,
        text_font_size="30pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)
# Invisible marks at the outer ends of the axis labels keep them inside the plot area
p.scatter(x=ticks["lx"] + ticks["ext_x"], y=ticks["ly"] + ticks["ext_y"], size=1, alpha=0.0)

# Hide the 2D axes and grid; the drawn box and axes replace them
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None

color_bar = ColorBar(
    color_mapper=color_mapper,
    width=60,
    height=1000,
    location=(0, 0),
    title=SPEED,
    title_text_font_size="42pt",
    title_text_color=INK,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    bar_line_color=None,
    background_fill_color=PAGE_BG,
    title_standoff=24,
    margin=40,
    padding=24,
)
p.add_layout(color_bar, "right")

p.title.text_font_size = f"{title_pt}pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML for the interactive version
output_file(f"plot-{THEME}.html")
save(p, resources=CDN, title="line-3d-trajectory · python · bokeh · anyplot.ai")

# Screenshot with headless Chrome via Selenium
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
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
