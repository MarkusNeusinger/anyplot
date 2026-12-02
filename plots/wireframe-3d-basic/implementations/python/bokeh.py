"""anyplot.ai
wireframe-3d-basic: Basic 3D Wireframe Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, LinearColorMapper, Range1d
from bokeh.plotting import figure
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous marks ramp carries the height coloring
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
ELEVATION = math.radians(30)  # viewing angle above the xy-plane
AZIMUTH = math.radians(45)  # rotation about the z-axis


def project(x, y, z):
    """Orthographic projection of 3D points to screen (u, v): azimuth rotation, then elevation tilt."""
    u = x * np.cos(AZIMUTH) - y * np.sin(AZIMUTH)
    v = (x * np.sin(AZIMUTH) + y * np.cos(AZIMUTH)) * np.sin(ELEVATION) + z * np.cos(ELEVATION)
    return u, v


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
X = "X"  # role: x
Y = "Y"  # role: y
Z = "Z"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("surface.csv")
# Ripple surface z = sin(sqrt(x^2 + y^2)) on a 30 x 30 grid, one row per grid point
grid = np.linspace(-4, 4, 30)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), Z: np.sin(np.hypot(gx, gy)).ravel()})

# Plot
surface = df.pivot_table(index=Y, columns=X, values=Z, sort=True)
xs, ys, zs = surface.columns.to_numpy(), surface.index.to_numpy(), surface.to_numpy()
gx, gy = np.meshgrid(xs, ys)
u, v = project(gx, gy, zs)


# Mesh segments in both directions: rows run along x (fixed y), columns along y (fixed x).
# Each grid edge is its own segment, colored by the mean height of its two ends.
def edges(a):
    return np.stack([a[:, :-1], a[:, 1:]], axis=-1).reshape(-1, 2)


row_u, row_v, row_z = edges(u), edges(v), edges(zs).mean(axis=1)
col_u, col_v, col_z = edges(u.T), edges(v.T), edges(zs.T).mean(axis=1)
line_u = list(np.concatenate([row_u, col_u]))
line_v = list(np.concatenate([row_v, col_v]))
direction = [f"{X} (row)"] * len(row_z) + [f"{Y} (column)"] * len(col_z)
index = list(np.repeat(np.arange(len(ys)), len(xs) - 1)) + list(np.repeat(np.arange(len(xs)), len(ys) - 1))
seg_z = np.concatenate([row_z, col_z])

# Height coloring: each segment takes the ramp color of its own height
z_lo, z_hi = float(np.nanmin(zs)), float(np.nanmax(zs))
ramp = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]
color_mapper = LinearColorMapper(palette=ramp, low=z_lo, high=z_hi)
mesh = ColumnDataSource({"xs": line_u, "ys": line_v, "direction": direction, "index": index, "seg_z": seg_z})

# Axes drawn on the bounding box: x and y along the two front floor edges, z on the left
# edge, each pushed outward so the labels stay clear of the mesh
x_lo, x_hi, y_lo, y_hi = xs.min(), xs.max(), ys.min(), ys.max()
gap = 0.12 * max(x_hi - x_lo, y_hi - y_lo)
axes = [
    # (title, values, line start, line end, direction of the tick labels in 3D)
    (X, np.linspace(x_lo, x_hi, 5), (x_lo, y_lo - gap, z_lo), (x_hi, y_lo - gap, z_lo), (0, -1, 0)),
    (Y, np.linspace(y_lo, y_hi, 5), (x_lo - gap, y_lo, z_lo), (x_lo - gap, y_hi, z_lo), (-1, 0, 0)),
    (Z, np.linspace(z_lo, z_hi, 5), (x_lo - gap, y_hi + gap, z_lo), (x_lo - gap, y_hi + gap, z_hi), (-1, 1, 0)),
]
axis_u, axis_v, ticks_u, ticks_v = [], [], [], []
tick_x, tick_y, tick_text = [], [], []
title_x, title_y, title_text = [], [], []
for name, values, start, end, outward in axes:
    start, end, outward = np.array(start), np.array(end), np.array(outward, dtype=float)
    along = np.argmax(np.abs(end - start))
    axis_u.append([project(*start)[0], project(*end)[0]])
    axis_v.append([project(*start)[1], project(*end)[1]])
    for value in values:
        point = start.copy()
        point[along] = value
        tick_end = project(*(point + 0.35 * gap * outward))
        ticks_u.append([project(*point)[0], tick_end[0]])
        ticks_v.append([project(*point)[1], tick_end[1]])
        label = project(*(point + 1.2 * gap * outward))
        tick_x.append(label[0])
        tick_y.append(label[1])
        tick_text.append(f"{round(value, 2):g}")
    title = project(*(start + (end - start) / 2 + 2.2 * gap * outward))
    title_x.append(title[0])
    title_y.append(title[1])
    title_text.append(name)

# Figure: 3200 x 1800 landscape canvas
p = figure(
    width=3200,
    height=1800,
    title="wireframe-3d-basic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    tools="",
    min_border_top=110,
    min_border_left=60,
    min_border_bottom=140,
)
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

wireframe = p.multi_line(
    xs="xs", ys="ys", source=mesh, line_color=transform("seg_z", color_mapper), line_width=2.5, line_alpha=0.85
)
p.add_tools(
    HoverTool(
        renderers=[wireframe],
        tooltips=[("Slice", "@direction"), ("Grid index", "@index"), (f"Mean {Z}", "@seg_z{0.00}")],
        line_policy="nearest",
    )
)

# Axis lines, ticks, tick values and titles
p.multi_line(xs=axis_u, ys=axis_v, line_color=INK_SOFT, line_width=4)
p.multi_line(xs=ticks_u, ys=ticks_v, line_color=INK_SOFT, line_width=3)
p.text(
    x=tick_x,
    y=tick_y,
    text=tick_text,
    text_color=INK_SOFT,
    text_font_size="34pt",
    text_align="center",
    text_baseline="middle",
)
p.text(
    x=title_x,
    y=title_y,
    text=title_text,
    text_color=INK,
    text_font_size="42pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
)

color_bar = ColorBar(
    color_mapper=color_mapper,
    title=Z,
    title_text_color=INK_SOFT,
    title_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    major_label_text_font_size="34pt",
    background_fill_color=PAGE_BG,
    label_standoff=12,
    width=24,
    height=1200,
    location=(0, 0),
)
p.add_layout(color_bar, "right")

# Ranges cover the mesh, the axes and their labels
all_u = np.concatenate([u.ravel(), np.ravel(axis_u), tick_x, title_x])
all_v = np.concatenate([v.ravel(), np.ravel(axis_v), tick_y, title_y])
pad_u, pad_v = 0.03 * np.ptp(all_u), 0.08 * np.ptp(all_v)
p.x_range = Range1d(all_u.min() - pad_u, all_u.max() + pad_u)
p.y_range = Range1d(all_v.min() - pad_v, all_v.max() + pad_v)

# Theme chrome
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save
html_file = Path(f"plot-{THEME}.html")
output_file(str(html_file))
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
driver.get(f"file://{html_file.resolve()}")
# headless Chrome's --window-size sets the OUTER window; pin the viewport exactly via CDP
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
