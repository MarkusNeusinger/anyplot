"""anyplot.ai
heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper, Title
from bokeh.plotting import figure
from bokeh.transform import transform as bk_transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored cells that fill the plot (fields stops), low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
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


SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: angular
DAY = "Day of week"  # role: radial
VISITS = "Visits per hour"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
rows = []
for d, day in enumerate(days):
    for h in range(24):
        if d < 5:
            visits = 100 + 820 * np.exp(-0.5 * ((h - 9) / 1.5) ** 2) + 640 * np.exp(-0.5 * ((h - 20) / 2.0) ** 2)
        else:
            visits = 80 + 510 * np.exp(-0.5 * ((h - 14) / 3.0) ** 2)
        rows.append((h, day, max(20, visits + np.random.normal(0, 25))))
df = pd.DataFrame(rows, columns=[HOUR, DAY, VISITS])

# Plot: reads only df and the constants above
hours = list(df[HOUR].unique())
rings = list(df[DAY].unique())
n_hours, n_rings = len(hours), len(rings)

# One data unit is PX_PER_UNIT pixels across and up, so the circle is CIRCLE_PX wide
CIRCLE_PX = 1790
min_r, max_r = 0.45, 1.0
PX_PER_UNIT = CIRCLE_PX / 2 / max_r
ring_width = (max_r - min_r) / n_rings
gap = 0.004
hour_idx = df[HOUR].map({h: i for i, h in enumerate(hours)}).to_numpy()
ring_idx = df[DAY].map({r: i for i, r in enumerate(rings)}).to_numpy()

cells = df.assign(
    inner=min_r + ring_idx * ring_width + gap,
    outer=min_r + (ring_idx + 1) * ring_width - gap,
    start=np.pi / 2 - 2 * np.pi * hour_idx / n_hours,
    end=np.pi / 2 - 2 * np.pi * (hour_idx + 1) / n_hours,
)
source = ColumnDataSource(cells)

color_mapper = LinearColorMapper(palette=SEQ256, low=df[VISITS].min(), high=df[VISITS].max())

W = H = 2400
title = "Website Traffic · heatmap-polar · python · bokeh · anyplot.ai"
label_r = max_r + 0.075  # hour labels: one equal distance from the centre, outside the circle
extent = max_r + 0.10
h_extent = label_r + 0.085  # side labels ('6am') need room inside the frame
frame_px = round(2 * h_extent * PX_PER_UNIT)
v_pad = 0.065  # extra room above and below, so 12am / 12pm clear the subtitle and the color bar
frame_h = round(2 * (extent + v_pad) * PX_PER_UNIT)
side_border = (W - frame_px) // 2
p = figure(
    width=W,
    height=H,
    frame_width=frame_px,
    frame_height=frame_h,
    x_range=(-h_extent, h_extent),
    y_range=(-extent - v_pad, extent + v_pad),
    title=title,
    toolbar_location=None,
    min_border_left=side_border,
    min_border_right=side_border,
    min_border_top=20,
    min_border_bottom=20,
)

cells_glyph = p.annular_wedge(
    x=0,
    y=0,
    inner_radius="inner",
    outer_radius="outer",
    start_angle="start",
    end_angle="end",
    direction="clock",
    fill_color=bk_transform(VISITS, color_mapper),
    line_color=PAGE_BG,
    line_width=1,
    source=source,
)

p.add_tools(
    HoverTool(
        renderers=[cells_glyph],
        tooltips=[(DAY, f"@{{{DAY}}}"), (HOUR, f"@{{{HOUR}}}:00"), (VISITS, f"@{{{VISITS}}}{{0}}")],
        point_policy="follow_mouse",
    )
)

# Hour labels at readable intervals, midnight at the top, clockwise
step = max(1, n_hours // 8)
for i in range(0, n_hours, step):
    angle = np.pi / 2 - 2 * np.pi * i / n_hours
    h = int(hours[i])
    p.add_layout(
        Label(
            x=label_r * np.cos(angle),
            y=label_r * np.sin(angle),
            text=f"{h % 12 or 12}{'am' if h < 12 else 'pm'}",
            text_align="center",
            text_baseline="middle",
            text_font_size="30pt",
            text_color=INK_SOFT,
        )
    )

# Ring labels at the centre of the first angular cell
cell_angle = np.pi / 2 - np.pi / n_hours
ring_px = ring_width * PX_PER_UNIT
cell_px = 2 * np.pi * min_r * PX_PER_UNIT / n_hours
longest = max(len(str(ring)) for ring in rings)
# Bold text: about 0.7 em per character wide; keep it inside one cell, radially and along the arc
day_pt = min(28, round(0.55 * ring_px * 0.75), round(0.8 * cell_px / (0.7 * longest) * 0.75))
for i, ring in enumerate(rings):
    mid_r = min_r + (i + 0.5) * ring_width
    p.add_layout(
        Label(
            x=mid_r * np.cos(cell_angle),
            y=mid_r * np.sin(cell_angle),
            text=str(ring),
            text_align="center",
            text_baseline="middle",
            text_font_size=f"{day_pt}pt",
            text_font_style="bold",
            text_color=INK,
        )
    )

# Colorbar below the ring, titled with the value column
color_bar = ColorBar(
    color_mapper=color_mapper,
    orientation="horizontal",
    location="center",
    width=1100,
    height=40,
    padding=10,
    title=VISITS,
    title_text_font_size="30pt",
    title_text_color=INK,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    bar_line_color=None,
    background_fill_color=PAGE_BG,
    border_line_color=None,
)
p.add_layout(color_bar, "below")

# Focal point: the busiest cell, found from df
peak = df.loc[df[VISITS].idxmax()]
peak_hour = int(peak[HOUR])
subtitle = (
    f"Busiest cell: {peak[DAY]} at {peak_hour % 12 or 12}{'am' if peak_hour < 12 else 'pm'}, {peak[VISITS]:.0f} visits"
)
p.add_layout(
    Title(text=subtitle, text_font_size="30pt", text_font_style="italic", text_color=INK_SOFT, align="center"), "above"
)

# Chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_font_size = f"{round(50 * (67 / len(title) if len(title) > 67 else 1.0))}pt"
p.title.text_color = INK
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
