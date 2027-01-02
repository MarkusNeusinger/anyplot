"""anyplot.ai
contour-filled: Filled Contour Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, FixedTicker, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
TARGET_BANDS = 10  # aim for this many evenly stepped color bands
REFINE = 4  # grid refinement factor that smooths band boundaries
LINE_WIDTH = 3  # thin contour lines along the band edges


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(color):
    """Relative luminance of a #RRGGBB color."""
    r, g, b = (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def refine(values, factor, axis):
    """Cubic (Catmull-Rom) interpolation of values to factor times as many samples along axis."""
    v = np.moveaxis(values, axis, 0)
    n = len(v)
    t = np.linspace(0, n - 1, (n - 1) * factor + 1)
    i = np.minimum(t.astype(int), n - 2)
    u = (t - i).reshape(-1, *[1] * (v.ndim - 1))
    p0, p1, p2, p3 = v[np.maximum(i - 1, 0)], v[i], v[i + 1], v[np.minimum(i + 2, n - 1)]
    out = 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u**2 + (3 * p1 - p0 - 3 * p2 + p3) * u**3)
    return np.moveaxis(out, 0, axis)


# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
ELEVATION = "Terrain Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
x_axis = np.linspace(-3, 3, 80)
y_axis = np.linspace(-3, 3, 80)
grid_x, grid_y = np.meshgrid(x_axis, y_axis)
surface = (
    1.5 * np.exp(-((grid_x - 1) ** 2 + (grid_y - 1) ** 2))
    + 2.0 * np.exp(-((grid_x + 1.5) ** 2 + (grid_y + 0.5) ** 2) / 1.5)
    + 1.0 * np.exp(-((grid_x - 0.5) ** 2 + (grid_y + 1.5) ** 2) / 0.8)
    - 0.5 * np.exp(-((grid_x + 0.5) ** 2 + (grid_y - 1.5) ** 2) / 0.5)
)
surface = (surface - surface.min()) / (surface.max() - surface.min()) * 2000
df = pd.DataFrame({EAST: grid_x.ravel(), NORTH: grid_y.ravel(), ELEVATION: surface.ravel()})

# Plot: reads only df and the constants above
field = df.pivot_table(index=NORTH, columns=EAST, values=ELEVATION, sort=True)
xs = field.columns.to_numpy()
ys = field.index.to_numpy()
z = field.to_numpy()
z_min, z_max = np.nanmin(z), np.nanmax(z)

# Evenly stepped levels on round numbers
raw_step = (z_max - z_min) / TARGET_BANDS
magnitude = 10 ** np.floor(np.log10(raw_step))
step = magnitude * next(m for m in (1, 2, 2.5, 5, 10) if m >= raw_step / magnitude)
levels = np.arange(np.floor(z_min / step) * step, z_max + step, step)
n_bands = len(levels) - 1

# One color per band from the sequential field ramp of the theme
band_colors = [ramp_color(SEQ_FIELDS, i / max(n_bands - 1, 1)) for i in range(n_bands)]

# Edge lines in whichever of INK and the page color contrasts more with the band below the edge
edge_levels = levels[1:-1]
edge_colors = [
    max((INK, PAGE_BG), key=lambda c: abs(luminance(c) - luminance(band_colors[i]))) for i in range(len(edge_levels))
]

# Grid refined by cubic interpolation so that the band edges stay smooth curves
fine = refine(refine(z, REFINE, 0), REFINE, 1)
fine_x = np.interp(np.linspace(0, len(xs) - 1, fine.shape[1]), np.arange(len(xs)), xs)
fine_y = np.interp(np.linspace(0, len(ys) - 1, fine.shape[0]), np.arange(len(ys)), ys)

p = figure(
    width=3200,
    height=1800,
    title="contour-filled · python · bokeh · anyplot.ai",
    x_axis_label=EAST,
    y_axis_label=NORTH,
    x_range=(xs.min(), xs.max()),
    y_range=(ys.min(), ys.max()),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    outline_line_color=INK_SOFT,
)

# Filled bands: the outer fill levels reach past the field so that its minimum and maximum stay inside a band
fill_levels = levels.copy()
fill_levels[0] = min(levels[0], fine.min()) - step * 1e-3
fill_levels[-1] = max(levels[-1], fine.max()) + step * 1e-3
p.contour(fine_x, fine_y, fine, fill_levels, fill_color=band_colors, line_color=None)

# Thin contour lines along every band edge
p.contour(fine_x, fine_y, fine, edge_levels, line_color=edge_colors, line_width=LINE_WIDTH)

# Invisible image layer that answers the hover with the elevation under the pointer
hover_layer = p.image(
    image=[fine],
    x=fine_x.min(),
    y=fine_y.min(),
    dw=fine_x.max() - fine_x.min(),
    dh=fine_y.max() - fine_y.min(),
    palette=band_colors,
    global_alpha=0,
)
p.add_tools(HoverTool(renderers=[hover_layer], tooltips=[(ELEVATION, "@image{0} m")]))

# Color bar: the same ten steps, a label at every level
color_mapper = LinearColorMapper(palette=band_colors, low=levels[0], high=levels[-1])
color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=FixedTicker(ticks=list(levels)),
    title=ELEVATION,
    title_text_font_size="34pt",
    title_text_color=INK,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    bar_line_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    label_standoff=18,
    title_standoff=24,
    width=60,
    padding=30,
)
p.add_layout(color_bar, "right")

# Style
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
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

# Save HTML, then screenshot it with headless Chrome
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
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
