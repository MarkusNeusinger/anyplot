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
from bokeh.models import (
    ColorBar,
    ColumnDataSource,
    FixedTicker,
    HoverTool,
    Label,
    LabelSet,
    LinearColorMapper,
    NumeralTickFormatter,
    Range1d,
)
from bokeh.plotting import figure
from bokeh.resources import CDN
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (read from environment)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint marks ramp for the colored line
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
LENGTH = "Length (m)"  # role: x
WIDTH = "Width (m)"  # role: y
HEIGHT = "Height (m)"  # role: z
SPEED = "Speed (m/s)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("track.csv")
# A closed roller coaster track, 1,000 points about 0.67 m apart: station, chain lift hill,
# drop, vertical loop, hill into a helix, return run and a U-turn back to the station.
# Each piece is a smooth curve in meters; the pieces join with matching direction.
n_dense = 3000
u = np.linspace(0.0, 1.0, n_dense)
ease = u * u * (3 - 2 * u)  # smooth start and end of a climb, a drop or a lateral shift
u_turn_r = 32.5  # radius of the U-turn that closes the track; it sets the width of 65 m
x_lift, x_crest, x_drop = u_turn_r + 8.0, u_turn_r + 68.0, u_turn_r + 96.0
loop_r, loop_dx, loop_dy, drop_dy = 11.0, 12.0, 7.0, 3.0
helix_x, helix_y, helix_r, helix_top, helix_end_z = 169.8, 42.0, 20.2, 22.0, 12.0
turn_z = 8.0
angle = 2 * np.pi * u
helix_angle = -np.pi / 2 + 1.5 * angle
loop_end = (x_drop + loop_dx, drop_dy + loop_dy)
helix_start_y = helix_y - helix_r
helix_exit_y = helix_y + helix_r
pieces = [
    (u_turn_r + (x_lift - u_turn_r) * u, 0 * u, 3 + 0 * u),  # station platform
    (x_lift + (x_crest - x_lift) * u, 0 * u, 3 + 40 * ease),  # chain lift hill
    (x_crest + (x_drop - x_crest) * u, drop_dy * ease, 43 - 40 * ease),  # first drop
    (x_drop + loop_r * np.sin(angle) + loop_dx * u, drop_dy + loop_dy * ease, 3 + loop_r * (1 - np.cos(angle))),  # loop
    (
        loop_end[0] + (helix_x - loop_end[0]) * ease,
        loop_end[1] + (helix_start_y - loop_end[1]) * ease,
        3 + (helix_top - 3) * ease,
    ),  # hill into the helix
    (
        helix_x + helix_r * np.cos(helix_angle),
        helix_y + helix_r * np.sin(helix_angle),
        helix_top - (helix_top - helix_end_z) * u,
    ),  # helix, one and a half turns
    (
        helix_x + (u_turn_r - helix_x) * u,
        helix_exit_y + (2 * u_turn_r - helix_exit_y) * (np.minimum(4 * u, 1) ** 2 * (3 - 2 * np.minimum(4 * u, 1))),
        helix_end_z - (helix_end_z - turn_z) * ease,
    ),  # return run
    (
        u_turn_r + u_turn_r * np.cos(np.pi / 2 + np.pi * u),
        u_turn_r + u_turn_r * np.sin(np.pi / 2 + np.pi * u),
        turn_z - (turn_z - 3) * ease,
    ),  # U-turn into the station
]
track = np.column_stack([np.concatenate(axis) for axis in zip(*pieces, strict=True)])
arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(track, axis=0), axis=1))])
arc_even = np.linspace(0.0, arc[-1], 1000, endpoint=False)
x, y, z = (np.interp(arc_even, arc, track[:, k]) for k in range(track.shape[1]))
# Speed from energy: chain lift at 3 m/s, then free rolling with friction, braking into the station
g, friction, brake_length = 9.81, 0.0625, 40.0
crest = int(np.argmax(z))
rolled = np.maximum(arc_even - arc_even[crest], 0.0)
speed = np.sqrt(np.maximum(9.0 + 2 * g * (z[crest] - z) - 2 * g * friction * rolled, 9.0))
speed[:crest] = 3.0
brake = np.clip((arc_even - (arc[-1] - brake_length)) / brake_length, 0.0, 1.0)
speed = np.clip(speed * (1 - brake * brake * (3 - 2 * brake)) + 3.0 * brake * brake * (3 - 2 * brake), 3.0, None)
df = pd.DataFrame({LENGTH: x, WIDTH: y, HEIGHT: z, SPEED: speed}).round(2)

# Plot: reads only df and the constants above
FRAME_W, FRAME_H = 2880, 1650
coords = df[[LENGTH, WIDTH, HEIGHT]].astype(float).to_numpy()
lo, hi = np.nanmin(coords, axis=0), np.nanmax(coords, axis=0)
hi = np.where(hi > lo, hi, lo + 1.0)  # a constant column still gets a visible axis

# Oblique view from the front right (azimuth 32 deg, elevation 40 deg), meters on one scale:
# x runs right and slightly toward the viewer, y runs away, z is up
azim, elev = np.radians(32), np.radians(40)
proj = np.array(
    [[np.cos(azim), -np.sin(azim) * np.sin(elev)], [np.sin(azim), np.cos(azim) * np.sin(elev)], [0.0, np.cos(elev)]]
)
depth = coords @ np.array([-np.sin(azim), np.cos(azim), 0.0])  # larger = farther from the viewer
screen = coords @ proj
corners = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])])
corner_xy = corners @ proj

# Scale and ranges: the box plus room in pixels for the axis numbers and titles
PAD_L, PAD_R, PAD_T, PAD_B = 300.0, 300.0, 30.0, 270.0
box_w = np.ptp(corner_xy[:, 0])
box_h = np.ptp(corner_xy[:, 1])
px_per_unit = min((FRAME_W - PAD_L - PAD_R) / box_w, (FRAME_H - PAD_T - PAD_B) / box_h)
x_left = corner_xy[:, 0].min() - PAD_L / px_per_unit - ((FRAME_W - PAD_L - PAD_R) / px_per_unit - box_w) / 2
y_bottom = corner_xy[:, 1].min() - PAD_B / px_per_unit - ((FRAME_H - PAD_T - PAD_B) / px_per_unit - box_h) / 2

title = "Roller Coaster · line-3d-trajectory · python · bokeh · anyplot.ai"
title_pt = round(50 * (67 / len(title) if len(title) > 67 else 1.0))

p = figure(
    frame_width=FRAME_W,
    frame_height=FRAME_H,
    title=title,
    toolbar_location=None,
    tools="pan,wheel_zoom,box_zoom,reset,save",
    x_range=Range1d(x_left, x_left + FRAME_W / px_per_unit),
    y_range=Range1d(y_bottom, y_bottom + FRAME_H / px_per_unit),
    min_border_top=110,
    min_border_bottom=10,
    min_border_left=40,
    min_border_right=10,
)


# Floor and the two far walls (x = min and y = max), each with a grid fainter than the line
def nice_ticks(v_lo, v_hi):
    raw_step = (v_hi - v_lo) / 4 or max(abs(v_hi), 1.0)
    magnitude = 10 ** np.floor(np.log10(raw_step))
    step = magnitude * next(m for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw_step)
    return np.arange(np.ceil(v_lo / step) * step, v_hi + step * 1e-9, step)


tick_values = [nice_ticks(lo[k], hi[k]) for k in range(3)]
faces = [
    (np.array([[lo[0], lo[1], lo[2]], [hi[0], lo[1], lo[2]], [hi[0], hi[1], lo[2]], [lo[0], hi[1], lo[2]]]), (0, 1)),
    (np.array([[lo[0], hi[1], lo[2]], [hi[0], hi[1], lo[2]], [hi[0], hi[1], hi[2]], [lo[0], hi[1], hi[2]]]), (0, 2)),
    (np.array([[lo[0], lo[1], lo[2]], [lo[0], hi[1], lo[2]], [lo[0], hi[1], hi[2]], [lo[0], lo[1], hi[2]]]), (1, 2)),
]
grid_xs, grid_ys = [], []
for quad, (ka, kb) in faces:
    quad_xy = quad @ proj
    p.patch(
        quad_xy[:, 0],
        quad_xy[:, 1],
        fill_color=INK,
        fill_alpha=0.04,
        line_color=INK_SOFT,
        line_alpha=0.35,
        line_width=2,
    )
    for ka_, kb_ in ((ka, kb), (kb, ka)):
        for value in tick_values[ka_]:
            start, end = quad[0].copy(), quad[0].copy()
            start[ka_] = end[ka_] = value
            start[kb_], end[kb_] = lo[kb_], hi[kb_]
            line = np.array([start, end]) @ proj
            grid_xs.append(line[:, 0])
            grid_ys.append(line[:, 1])
p.multi_line(grid_xs, grid_ys, line_color=INK, line_alpha=0.12, line_width=2)

# The path: consecutive segments (the last one closes the track), far ones first, colored by speed
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=df[SPEED].min(), high=df[SPEED].max())
nxt = np.roll(np.arange(len(df)), -1)
order = np.argsort(-(depth + depth[nxt]))
segments = ColumnDataSource(
    data={
        "x0": screen[order, 0],
        "y0": screen[order, 1],
        "x1": screen[nxt[order], 0],
        "y1": screen[nxt[order], 1],
        "v": df[SPEED].to_numpy()[order],
    }
)
p.segment(
    x0="x0",
    y0="y0",
    x1="x1",
    y1="y1",
    source=segments,
    line_color={"field": "v", "transform": color_mapper},
    line_width=7,
    line_cap="round",
)

# Invisible points on every row answer the hover with that point's values
hover_source = ColumnDataSource(df.assign(px=screen[:, 0], py=screen[:, 1]))
hover_points = p.scatter(
    x="px",
    y="py",
    source=hover_source,
    size=14,
    fill_color=INK_SOFT,
    line_color=None,
    alpha=0.0,
    hover_fill_color=INK,
    hover_alpha=0.35,
)
p.add_tools(
    HoverTool(
        renderers=[hover_points],
        tooltips=[
            (LENGTH, f"@{{{LENGTH}}}{{0.0}}"),
            (WIDTH, f"@{{{WIDTH}}}{{0.0}}"),
            (HEIGHT, f"@{{{HEIGHT}}}{{0.0}}"),
            (SPEED, f"@{{{SPEED}}}{{0.0}}"),
        ],
        mode="mouse",
    )
)

# Axes along three outer edges of the box, numbers outside the box and clear of the path:
# length along the front floor edge, width along the right floor edge, height up the front left edge
axes = (
    (np.array([lo[0], lo[1], lo[2]]), 0),
    (np.array([hi[0], lo[1], lo[2]]), 1),
    (np.array([lo[0], lo[1], lo[2]]), 2),
)
center = ((lo + hi) / 2) @ proj
TICK_PX, NUMBER_PX, TITLE_PX = 22.0, 88.0, 215.0
ticks = {"x0": [], "y0": [], "x1": [], "y1": [], "lx": [], "ly": [], "text": []}
for (start_3d, k), name in zip(axes, (LENGTH, WIDTH, HEIGHT), strict=True):
    end_3d = start_3d.copy()
    end_3d[k] = hi[k]
    corner, end = start_3d @ proj, end_3d @ proj
    direction = (end - corner) / np.linalg.norm(end - corner)
    perp = np.array([-direction[1], direction[0]])
    if np.dot(perp, (corner + end) / 2 - center) < 0:
        perp = -perp  # away from the box
    p.line(x=[corner[0], end[0]], y=[corner[1], end[1]], line_color=INK_SOFT, line_width=4)
    for value in tick_values[k]:
        point_3d = start_3d.copy()
        point_3d[k] = value
        pos = point_3d @ proj
        ticks["x0"].append(pos[0])
        ticks["y0"].append(pos[1])
        ticks["x1"].append(pos[0] + TICK_PX / px_per_unit * perp[0])
        ticks["y1"].append(pos[1] + TICK_PX / px_per_unit * perp[1])
        ticks["lx"].append(pos[0] + NUMBER_PX / px_per_unit * perp[0])
        ticks["ly"].append(pos[1] + NUMBER_PX / px_per_unit * perp[1])
        ticks["text"].append(f"{value:g}")
    title_pos = (corner + end) / 2 + TITLE_PX / px_per_unit * perp
    p.add_layout(
        Label(
            x=title_pos[0],
            y=title_pos[1],
            text=name,
            text_font_size="40pt",
            text_color=INK,
            text_font_style="bold",
            text_align="left" if perp[0] > 0.3 else "center",
            text_baseline="middle",
            angle=np.pi / 2 if name == HEIGHT else 0.0,
        )
    )

tick_source = ColumnDataSource(data=ticks)
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", source=tick_source, line_color=INK_SOFT, line_width=3)
p.add_layout(
    LabelSet(
        x="lx",
        y="ly",
        text="text",
        source=tick_source,
        text_font_size="34pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)

# The station: a small ring on the first point of the table, named beside it
p.scatter(
    x=[screen[0, 0]], y=[screen[0, 1]], size=26, fill_color=PAGE_BG, line_color=INK, line_width=5, marker="circle"
)
p.add_layout(
    Label(
        x=screen[0, 0],
        y=screen[0, 1],
        text="Station",
        x_offset=-22,
        y_offset=-40,
        text_font_size="32pt",
        text_color=INK,
        text_font_style="bold",
        text_align="right",
        text_baseline="top",
    )
)

# Hide the 2D axes and grid; the drawn 3D box replaces them
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Color bar for speed, with round labels
speed_lo, speed_hi = df[SPEED].min(), df[SPEED].max()
color_bar = ColorBar(
    color_mapper=color_mapper,
    width=60,
    height=int(FRAME_H * 0.5),
    location="center",
    ticker=FixedTicker(ticks=list(np.arange(np.ceil(speed_lo / 5) * 5, speed_hi + 1e-9, 5))),
    formatter=NumeralTickFormatter(format="0"),
    title=SPEED,
    title_text_font_size="42pt",
    title_text_color=INK,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    bar_line_color=None,
    background_fill_color=PAGE_BG,
    title_standoff=18,
    margin=8,
    padding=12,
)
p.add_layout(color_bar, "right")

# Style
p.title.text_font_size = f"{title_pt}pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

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
