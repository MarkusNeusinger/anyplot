""" anyplot.ai
contour-basic: Basic Contour Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# bokeh.py shadows the installed bokeh package — remove current dir from path
sys.path = [p for p in sys.path if p not in ("", os.getcwd())]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import FixedTicker, HoverTool, Label, LinearColorMapper, NumeralTickFormatter
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for filled fields, as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper-style palette: the stops sampled at 256 even steps
ANYPLOT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

TARGET_LEVELS = 16  # about this many isolines; the step is rounded to 1, 2 or 5 times a power of ten
LABEL_EVERY = 4  # every 4th isoline carries a value label

# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
_gx, _gy = np.meshgrid(np.linspace(0, 10, 100), np.linspace(0, 10, 100))
df = pd.DataFrame(
    {
        EAST: _gx.ravel(),
        NORTH: _gy.ravel(),
        ELEVATION: (
            850 * np.exp(-((_gx - 7) ** 2 + (_gy - 7) ** 2) / 4.0)
            + 550 * np.exp(-((_gx - 2.5) ** 2 + (_gy - 3) ** 2) / 3.0)
            - 180 * np.exp(-((_gx - 5) ** 2 + (_gy - 5) ** 2) / 8.0)
            + 12 * _gx
            + 350
        ).ravel(),
    }
)

# Plot: reads only df and the constants above
grid = df.pivot_table(index=NORTH, columns=EAST, values=ELEVATION)
x = grid.columns.to_numpy()
y = grid.index.to_numpy()
X, Y = np.meshgrid(x, y)
elevation = grid.to_numpy()
z_min, z_max = np.nanmin(elevation), np.nanmax(elevation)

# Isolines at round values: a 1-2-5 step, levels at whole multiples of it
raw_step = (z_max - z_min) / TARGET_LEVELS
power = 10.0 ** np.floor(np.log10(raw_step))
step = power * min((1, 2, 5, 10), key=lambda m: abs(m * power - raw_step))
levels = np.round(np.arange(np.ceil(z_min / step), np.floor(z_max / step) + 1) * step, 10)
decimals = len(f"{step:g}".partition(".")[2])  # 0 for a step of 50, 2 for a step of 0.25
level_format = "0" if decimals == 0 else "0." + "0" * decimals
# Labels on every 4th multiple of the step; the top ring is a few pixels wide and stays unlabeled
labeled = [v for v in levels[:-1] if np.isclose(v / (LABEL_EVERY * step), round(v / (LABEL_EVERY * step)))]

# Equal scale (1 km east as long as 1 km north) when both axes share a unit; other axes fill the frame
same_unit = "(" in EAST and "(" in NORTH and EAST.rpartition("(")[2] == NORTH.rpartition("(")[2]

W, H = 2400, 2400
p = figure(
    width=W,
    height=H,
    title="Mountain Terrain · contour-basic · python · bokeh · anyplot.ai",
    x_axis_label=EAST,
    y_axis_label=NORTH,
    toolbar_location=None,
    x_range=(x.min(), x.max()),
    y_range=(y.min(), y.max()),
    match_aspect=same_unit,
    min_border_bottom=160 + (100 if same_unit else 0),
    min_border_left=180,
    min_border_top=110 + (100 if same_unit else 0),
    min_border_right=50,
)

# Outer bands run to the data's minimum and maximum so no area stays unfilled beyond the first and last isoline
fill_levels = np.concatenate([[z_min - step / 100], levels, [z_max + step / 100]])
contour = p.contour(
    x=X,
    y=Y,
    z=elevation,
    levels=fill_levels,
    fill_color=ANYPLOT_SEQ256,
    line_color=PAGE_BG,
    line_width=2,
    line_alpha=0.45,
)

colorbar = contour.construct_color_bar(
    title=ELEVATION,
    title_text_font_size="42pt",
    title_text_color=INK,
    title_text_font_style="normal",
    title_standoff=20,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    border_line_color=None,
    width=60,
    padding=20,
)
colorbar.ticker = FixedTicker(ticks=[float(v) for v in levels])  # one label per isoline
colorbar.formatter = NumeralTickFormatter(format=level_format)
p.add_layout(colorbar, "right")

# Invisible image renderer — enables HoverTool elevation readout in the HTML artifact
_mapper = LinearColorMapper(palette=ANYPLOT_SEQ256, low=np.nanmin(elevation), high=np.nanmax(elevation))
# padded by half a cell so the plot edges still hit a pixel
_hx, _hy = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
_img_r = p.image(
    image=[elevation],
    x=x.min() - _hx,
    y=y.min() - _hy,
    dw=x.max() - x.min() + 2 * _hx,
    dh=y.max() - y.min() + 2 * _hy,
    color_mapper=_mapper,
    alpha=0,
)
p.add_tools(
    HoverTool(
        renderers=[_img_r],
        # one block at the size of the tick labels; the tooltip box keeps the library's own colors
        tooltips=f"<div style='font-size:34pt'>Position: ($x{{0.0}}, $y{{0.0}})<br>{ELEVATION}: @image{{0.[00]}}</div>",
    )
)

# Contour level labels on key isolines, placed away from the borders
for _level in labeled:
    _diff = np.abs(elevation - _level)
    _ny, _nx = _diff.shape
    _diff[: _ny // 22, :] = np.inf
    _diff[-(_ny // 22) :, :] = np.inf
    _diff[:, : _nx // 22] = np.inf
    _diff[:, -(_nx // 22) :] = np.inf
    _iy, _ix = np.unravel_index(_diff.argmin(), _diff.shape)
    if np.isfinite(_diff[_iy, _ix]):
        p.add_layout(
            Label(
                x=float(x[_ix]),
                y=float(y[_iy]),
                text=f"{_level:.{decimals}f}",
                text_font_size="34pt",
                text_color=INK,
                text_align="center",
                text_baseline="middle",
                background_fill_color=PAGE_BG,
                background_fill_alpha=0.8,
                border_line_color=INK_SOFT,
                border_line_alpha=0.4,
            )
        )

# Typography — sized for the 2400×2400 canvas
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.title.align = "center"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_standoff = 28
p.yaxis.axis_label_standoff = 28

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # frameless — cleaner minimalist look

p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Filled contour covers the plot area — disable grid to avoid noise
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

p.xaxis.ticker.desired_num_ticks = 10
p.yaxis.ticker.desired_num_ticks = 8

# Save HTML (interactive catalog artifact)
output_file(f"plot-{THEME}.html", title="contour-basic · bokeh · anyplot.ai")
save(p)

# Screenshot with headless Chrome — CDP device override ensures exact W×H pixel output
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
