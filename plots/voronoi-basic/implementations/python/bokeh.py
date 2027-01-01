"""anyplot.ai
voronoi-basic: Voronoi Diagram for Spatial Partitioning
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from scipy.spatial import Voronoi
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: cells cycle through all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
X = "Easting (km)"  # role: x
Y = "Northing (km)"  # role: y

# Data: 20 invented cell-tower sites in a 10 km x 10 km service area;
# replace this block with your own table, for example df = pd.read_csv("towers.csv")
rng = np.random.default_rng(42)
n_points = 20
df = pd.DataFrame({X: rng.uniform(1, 9, n_points), Y: rng.uniform(1, 9, n_points)})

# Plot: reads only df and the constants above
df = df.dropna(subset=[X, Y])  # a seed without both coordinates has no cell
x, y = df[X].to_numpy(), df[Y].to_numpy()
points = np.column_stack([x, y])
n_points = len(df)

# Square clipping box around the seeds, so one unit is equally long on both axes:
# the seeds' larger extent plus padding, rounded up to a round step, centred on the seeds
side = 1.25 * max(np.ptp(x), np.ptp(y))
step = 10 ** np.floor(np.log10(side))
side = np.ceil(round(side / step, 9)) * step
x_min = np.floor(round((x.min() + x.max() - side) / 2 / step, 9)) * step
y_min = np.floor(round((y.min() + y.max() - side) / 2 / step, 9)) * step
x_max, y_max = x_min + side, y_min + side

# Mirror the seeds across the four box edges so every original cell is finite and ends at the box
mirrored = []
for px, py in points:
    mirrored.append([2 * x_min - px, py])
    mirrored.append([2 * x_max - px, py])
    mirrored.append([px, 2 * y_min - py])
    mirrored.append([px, 2 * y_max - py])
all_points = np.vstack([points, mirrored])

# Compute Voronoi diagram
vor = Voronoi(all_points)

# Square canvas; the plot frame is a square that fills it
p = figure(
    width=2400,
    height=2400,
    frame_width=2130,
    frame_height=2130,
    title="voronoi-basic · python · bokeh · anyplot.ai",
    x_axis_label=X,
    y_axis_label=Y,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=90,
    x_range=(x_min, x_max),
    y_range=(y_min, y_max),
)

# Draw Voronoi regions for original points only
for idx in range(n_points):
    region_idx = vor.point_region[idx]
    region = vor.regions[region_idx]

    if not region or -1 in region:
        continue

    polygon = np.clip(vor.vertices[region], [x_min, y_min], [x_max, y_max])
    cell_color = IMPRINT_PALETTE[idx % len(IMPRINT_PALETTE)]
    p.patch(polygon[:, 0], polygon[:, 1], fill_color=cell_color, fill_alpha=0.5, line_color=INK_SOFT, line_width=2.5)

# Draw seed points prominently
source = ColumnDataSource(df)
seeds = p.scatter(X, Y, source=source, size=26, fill_color=INK, line_color=PAGE_BG, line_width=5)
p.add_tools(HoverTool(renderers=[seeds], tooltips=[(X, f"@{{{X}}}{{0.00}}"), (Y, f"@{{{Y}}}{{0.00}}")]))

# Styling
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_font_size = "50pt"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK_SOFT
p.ygrid.grid_line_color = INK_SOFT
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

# Save
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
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
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
