"""anyplot.ai
heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
Library: bokeh 3.9.0 | Python 3.13.13
Quality: pending | Created: 2026-05-13
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, Label, LinearColorMapper
from bokeh.plotting import figure
from bokeh.transform import transform as bk_transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (all eight positions; this plot colors cells by a continuous ramp)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells (fields stops), as (position, hex)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Canvas: square
W, H = 2400, 2400

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: angular
DAY = "Day of week"  # role: radial
VISITS = "Visits per hour"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
rows = []
for d, day in enumerate(day_names):
    for h in range(24):
        if d < 5:
            base = 100 + 820 * np.exp(-0.5 * ((h - 9) / 1.5) ** 2) + 640 * np.exp(-0.5 * ((h - 20) / 2.0) ** 2)
        else:
            base = 80 + 510 * np.exp(-0.5 * ((h - 14) / 3.0) ** 2)
        rows.append({DAY: day, HOUR: h, VISITS: max(20, base + np.random.normal(0, 25))})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
days = list(df[DAY].unique())
n_hours = int(df[HOUR].max()) + 1
inner_r, outer_r = 0.28, 1.05
ring_width = (outer_r - inner_r) / len(days)
gap = 0.004

IN_R, OUT_R, START, END = "inner_r", "outer_r", "start", "end"  # derived glyph columns
ring = df[DAY].map({day: i for i, day in enumerate(days)})
cells = df.copy()
cells[IN_R] = inner_r + ring * ring_width + gap
cells[OUT_R] = inner_r + (ring + 1) * ring_width - gap
cells[START] = np.pi / 2 - 2 * np.pi * df[HOUR] / n_hours
cells[END] = np.pi / 2 - 2 * np.pi * (df[HOUR] + 1) / n_hours
source = ColumnDataSource(cells)

palette256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]
color_mapper = LinearColorMapper(palette=palette256, low=df[VISITS].min(), high=df[VISITS].max())

title = "Website Traffic · heatmap-polar · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    x_range=(-1.3, 1.3),
    y_range=(-1.3, 1.3),
    match_aspect=True,
    title=title,
    toolbar_location=None,
    min_border_top=90,
    min_border_bottom=40,
    min_border_left=40,
    min_border_right=40,
)

p.annular_wedge(
    x=0,
    y=0,
    inner_radius=IN_R,
    outer_radius=OUT_R,
    start_angle=START,
    end_angle=END,
    direction="clock",
    fill_color=bk_transform(VISITS, color_mapper),
    line_color=PAGE_BG,
    line_width=1.5,
    source=source,
)

# Hour labels every 3 hours: midnight at the top, hours clockwise
for h in range(0, n_hours, 3):
    angle = np.pi / 2 - 2 * np.pi * h / n_hours
    hour_12 = h % 12 or 12
    p.add_layout(
        Label(
            x=1.14 * np.cos(angle),
            y=1.14 * np.sin(angle),
            text=f"{hour_12}{'am' if h < 12 else 'pm'}",
            text_align="center",
            text_baseline="middle",
            text_font_size="30pt",
            text_color=INK_SOFT,
        )
    )

# Ring labels at the first hour's cell, one per ring from the center outward
cell_angle = np.pi / 2 - np.pi / n_hours
for i, day in enumerate(days):
    mid_r = inner_r + (i + 0.5) * ring_width
    p.add_layout(
        Label(
            x=mid_r * np.cos(cell_angle),
            y=mid_r * np.sin(cell_angle),
            text=str(day),
            text_align="center",
            text_baseline="middle",
            text_font_size="22pt",
            text_font_style="bold",
            text_color=INK,
            background_fill_color=PAGE_BG,
            background_fill_alpha=0.85,
        )
    )

color_bar = ColorBar(
    color_mapper=color_mapper,
    width=50,
    height=1500,
    title_text_font_style="normal",
    padding=20,
    title=VISITS,
    title_text_font_size="30pt",
    title_text_color=INK,
    title_standoff=20,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    major_tick_line_color=INK_SOFT,
    bar_line_color=None,
)
p.add_layout(color_bar, "right")

# Chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_font_size = "40pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.title.align = "center"
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Save HTML + PNG
output_file(f"plot-{THEME}.html")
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
