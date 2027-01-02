"""anyplot.ai
quiver-basic: Basic Quiver Plot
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
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, LinearColorMapper, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (arrows sit on the page): (position, hex) stops, low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0) if p1 > p0 else 0.0
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors: sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
X_POS = "East–West distance (km)"  # role: x
Y_POS = "North–South distance (km)"  # role: y
U_WIND = "Eastward wind (km/h)"  # role: u
V_WIND = "Northward wind (km/h)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("wind_field.csv")
# Counterclockwise vortex on a 15 x 15 grid: u = -y, v = x, scaled to a brisk-breeze peak
grid = np.linspace(-2, 2, 15)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X_POS: gx.ravel(), Y_POS: gy.ravel(), U_WIND: -gy.ravel() * 10, V_WIND: gx.ravel() * 10})

# Plot: reads only df and the constants above
x = df[X_POS].to_numpy()
y = df[Y_POS].to_numpy()
u = df[U_WIND].to_numpy()
v = df[V_WIND].to_numpy()
speed = np.hypot(u, v)
max_speed = np.nanmax(speed)

# One scale for the whole field: the longest arrow spans 65 % of the grid spacing
spacing = np.diff(np.unique(x)).min()
length = speed / max_speed * spacing * 0.65
safe_speed = np.where(speed > 0, speed, 1.0)
dx = u / safe_speed
dy = v / safe_speed

# Arrow geometry: the tail sits on the grid point, the head is a filled triangle at the tip
head_len = length * 0.30
head_wid = length * 0.18
tip_x = x + dx * length
tip_y = y + dy * length
base_x = tip_x - dx * head_len
base_y = tip_y - dy * head_len
left_x = base_x - dy * head_wid
left_y = base_y + dx * head_wid
right_x = base_x + dy * head_wid
right_y = base_y - dx * head_wid

colors = [ramp_color(SEQ_MARKS, s / max_speed) for s in speed]

# Canvas: 2400x2400 square so one km is as long on both axes; toolbar off so the PNG keeps its full height
W, H = 2400, 2400
# A square frame with equal spans on both axes gives the same pixels per km on x and y
FRAME = 1960
half_span = max(np.ptp(x), np.ptp(y)) / 2 + spacing * 1.2
x_mid = (np.nanmin(x) + np.nanmax(x)) / 2
y_mid = (np.nanmin(y) + np.nanmax(y)) / 2
p = figure(
    frame_width=FRAME,
    frame_height=FRAME,
    title="quiver-basic · python · bokeh · anyplot.ai",
    x_axis_label=X_POS,
    y_axis_label=Y_POS,
    x_range=(x_mid - half_span, x_mid + half_span),
    y_range=(y_mid - half_span, y_mid + half_span),
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)
p.add_layout(
    Title(
        text="Counterclockwise vortex wind field, color encodes wind speed", text_font_size="28pt", text_color=INK_SOFT
    ),
    "above",
)

# Theme-adaptive chrome
p.outline_line_color = None
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
for axis in (p.xaxis, p.yaxis):
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_size = "42pt"
    axis.major_label_text_color = INK_SOFT
    axis.major_label_text_font_size = "34pt"
    axis.axis_line_color = None
    axis.major_tick_line_color = None
    axis.minor_tick_line_color = None
for grid_lines in (p.xgrid, p.ygrid):
    grid_lines.grid_line_color = INK
    grid_lines.grid_line_alpha = 0.15

# Arrow shafts stop at the head's base; round caps keep near-zero arrows visible as dots
shafts = ColumnDataSource(data={"x0": x, "y0": y, "x1": base_x, "y1": base_y, "speed": speed, "color": colors})
shaft_glyph = p.segment(
    x0="x0", y0="y0", x1="x1", y1="y1", source=shafts, line_width=6, line_cap="round", line_color="color"
)
# Hovering an arrow shows its tail position and speed with units
p.add_tools(
    HoverTool(
        renderers=[shaft_glyph],
        tooltips=[(X_POS, "@x0{0.00} km"), (Y_POS, "@y0{0.00} km"), ("Wind speed", "@speed{0.0} km/h")],
    )
)

# Arrowheads as filled triangles
heads = ColumnDataSource(
    data={
        "xs": np.column_stack([tip_x, left_x, right_x]).tolist(),
        "ys": np.column_stack([tip_y, left_y, right_y]).tolist(),
        "color": colors,
    }
)
p.patches(xs="xs", ys="ys", source=heads, fill_color="color", line_color="color", line_width=2)

# Color bar names the quantity and its unit
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=0.0, high=float(max_speed))
color_bar = ColorBar(
    color_mapper=color_mapper,
    label_standoff=16,
    title="Wind speed (km/h)",
    title_text_color=INK,
    title_text_font_size="34pt",
    title_text_font_style="normal",
    major_label_text_color=INK_SOFT,
    major_label_text_font_size="34pt",
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
    bar_line_color=None,
    width=60,
    padding=24,
)
p.add_layout(color_bar, "right")

# Save interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html", title="quiver-basic · python · bokeh · anyplot.ai")
save(p)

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
# Pin the viewport exactly and paint the page in the theme color so no white edge shows
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
