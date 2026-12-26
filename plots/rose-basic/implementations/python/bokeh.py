"""anyplot.ai
rose-basic: Basic Rose Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


# Remove this script's directory from sys.path to prevent bokeh.py from
# shadowing the installed bokeh package when Python adds the script dir.
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
HOUR = "Hour"  # role: category
RIDES = "Rides"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("counter.csv")
# Invented bicycle counter on one workday: commute peaks at 08 and 17, quiet nights
rides = [24, 19, 15, 17, 30, 85, 230, 420, 540, 340, 230, 210, 280, 250, 230, 280, 420, 560, 400, 200, 120, 100, 60, 35]
df = pd.DataFrame({HOUR: [f"{h:02d}" for h in range(len(rides))], RIDES: rides})

# Plot
max_val = df[RIDES].max()
n = len(df)
angle_width = 2 * np.pi / n

# Equal slices, clockwise, the first category centered at the top
center_angles = np.array([np.pi / 2 - i * angle_width for i in range(n)])
start_angles = center_angles + angle_width / 2
end_angles = center_angles - angle_width / 2

# Radial scale from zero, rings at round values
magnitude = 10 ** np.floor(np.log10(max_val / 5))
ring_step = magnitude * next(m for m in (1, 2, 5, 10) if m * magnitude * 5 >= max_val)
scale_max = np.ceil(max_val / ring_step) * ring_step
ring_values = [ring_step * k for k in range(1, int(round(scale_max / ring_step)) + 1)]
radii = df[RIDES] / scale_max

source = ColumnDataSource(df.assign(start_angle=start_angles, end_angle=end_angles, radius=radii))

# Square canvas: a rose has no preferred horizontal axis
W = H = 2400

p = figure(
    width=W,
    height=H,
    title="rose-basic · python · bokeh · anyplot.ai",
    x_range=(-1.2, 1.2),
    y_range=(-1.2, 1.2),
    match_aspect=True,
    tools="",
    toolbar_location=None,
    min_border=20,
)

# Rings first, solid and faint, so the wedges sit on top of them
for v in ring_values:
    p.circle(x=0, y=0, radius=v / scale_max, fill_color=None, line_color=INK, line_alpha=0.25, line_width=2)

# Wedges: one opaque color, page-colored separators; a zero draws an empty sector
wedge_renderer = p.wedge(
    x=0,
    y=0,
    radius="radius",
    start_angle="end_angle",
    end_angle="start_angle",
    source=source,
    fill_color=BRAND,
    line_color=PAGE_BG,
    line_width=2,
    hover_line_color=INK,
)
tooltip = f'<div style="font-size: 34pt; padding: 6px 10px;">{HOUR} @{{{HOUR}}}: @{{{RIDES}}} rides</div>'
p.add_tools(HoverTool(renderers=[wedge_renderer], tooltips=tooltip))

# Hour labels centered outside each wedge
label_radius = 1.09
p.text(
    x=label_radius * np.cos(center_angles),
    y=label_radius * np.sin(center_angles),
    text=df[HOUR].tolist(),
    text_align="center",
    text_baseline="middle",
    text_font_size="38pt",
    text_color=INK,
)

# Ring values, each centered on its ring on the boundary between hours 02 and 03
ring_angle = np.pi / 2 - 2.5 * angle_width
p.text(
    x=[v / scale_max * np.cos(ring_angle) for v in ring_values],
    y=[v / scale_max * np.sin(ring_angle) for v in ring_values],
    text=[f"{v:g}" for v in ring_values],
    text_align="center",
    text_baseline="middle",
    text_font_size="34pt",
    text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    background_fill_alpha=1.0,
)

# Title and subtitle naming what the value counts
p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.add_layout(
    Title(
        text="Bicycle rides counted in each hour of a workday",
        align="center",
        text_font_size="38pt",
        text_color=INK_SOFT,
        text_font_style="normal",
    ),
    "above",
)

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Hide axes (not needed for rose chart)
p.axis.visible = False
p.grid.visible = False

# Write the interactive HTML (also a required catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot it with headless Chrome — export_png's chromedriver probe is
# unreliable in this environment, so render the saved HTML directly instead.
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
# Headless Chrome's --window-size sets the OUTER window, which still reserves
# a phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
