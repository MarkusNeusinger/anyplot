""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DOT_MEANS = "One dot is one truck"
TARGET_BINS = 15  # about this many bins across the value range, rounded to a 1-2-2.5-5 step
LABEL_STRIP = 95  # px below each baseline for the group label
NOTE_STRIP = 90  # px above the top group for the reading note

# Columns: set these to your table's column names
TURNAROUND = "Dock turnaround time (min)"  # role: value
DEPOT = "Depot"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("dock_times.csv")
np.random.seed(42)
halden = np.round(np.random.gamma(shape=9, scale=4.2, size=37)) + 12
marsh_lane = np.round(np.random.gamma(shape=14, scale=2.2, size=30)) + 9
marsh_lane = np.append(marsh_lane, 104)  # a reefer truck held at the dock for a cooling fault
df = pd.DataFrame(
    {
        TURNAROUND: np.concatenate([halden, marsh_lane]),
        DEPOT: ["Halden depot"] * len(halden) + ["Marsh Lane hub"] * len(marsh_lane),
    }
)

# Plot: reads only df and the constants above
dots = df.dropna(subset=[TURNAROUND, DEPOT]).sort_values(TURNAROUND, kind="stable").copy()
groups = list(df[DEPOT].dropna().unique())
lo, hi = dots[TURNAROUND].min(), dots[TURNAROUND].max()

# Equal bins on one shared number line; a value on a bin border goes to the bin on the right
raw_step = max(hi - lo, 1e-9) / TARGET_BINS
magnitude = 10 ** np.floor(np.log10(raw_step))
bin_width = min((s * magnitude for s in (1, 2, 2.5, 5, 10)), key=lambda s: abs(s - raw_step))
origin = np.floor(lo / bin_width) * bin_width
dots["bin"] = np.floor((dots[TURNAROUND] - origin) / bin_width + 1e-9).astype(int)
dots["center"] = origin + (dots["bin"] + 0.5) * bin_width
dots["rank"] = dots.groupby([DEPOT, "bin"], sort=False).cumcount()
tallest = dots.groupby(DEPOT, sort=False)["rank"].max().add(1).reindex(groups)
counts = dots.groupby(DEPOT, sort=False).size().reindex(groups)
x_start = origin - bin_width
x_end = origin + (dots["bin"].max() + 2) * bin_width

# Canvas: fixed borders around a fixed frame, so one y unit is one screen pixel
W, H = 3200, 1800
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 90, 90, 120, 175
frame_w = W - BORDER_LEFT - BORDER_RIGHT
frame_h = H - BORDER_TOP - BORDER_BOTTOM

# Dot diameter: as wide as a bin, or smaller so every group's tallest stack fits
bin_px = bin_width * frame_w / (x_end - x_start)
room = frame_h - NOTE_STRIP - len(groups) * LABEL_STRIP
diameter = min(bin_px, room / tallest.sum())
slack = (room - tallest.sum() * diameter) / len(groups)

# Baselines from the bottom up, the first group on top
baselines = {}
level = 0.0
for group in reversed(groups):
    level += LABEL_STRIP + slack / 2
    baselines[group] = level
    level += tallest[group] * diameter + slack / 2
dots["y"] = dots[DEPOT].map(baselines) + (dots["rank"] + 0.5) * diameter

title = "Truck Dock Turnaround · dot-stacked · python · bokeh · anyplot.ai"
p = figure(
    frame_width=frame_w,
    frame_height=frame_h,
    x_range=Range1d(x_start, x_end),
    y_range=Range1d(0, frame_h),
    title=title,
    x_axis_label=TURNAROUND,
    y_axis_location=None,
    toolbar_location=None,
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
)

for i, group in enumerate(groups):
    rows = dots[dots[DEPOT] == group]
    p.add_layout(Span(location=baselines[group], dimension="width", line_color=INK_SOFT, line_width=3))
    p.scatter(
        x="center",
        y="y",
        source=ColumnDataSource(rows),
        size=diameter,
        fill_color=IMPRINT_PALETTE[i],
        line_color=PAGE_BG,
        line_width=max(1.5, diameter * 0.04),
        name="dots",
    )
    p.add_layout(
        Label(
            x=x_start,
            y=baselines[group],
            x_offset=12,
            y_offset=-14,
            text=f"{group} (n = {counts[group]})",
            text_baseline="top",
            text_font_size="34pt",
            text_font_style="bold",
            text_color=INK,
        )
    )

unit = TURNAROUND.rsplit("(", 1)[-1].rstrip(")") if "(" in TURNAROUND else ""
p.add_layout(
    Label(
        x=x_end,
        y=frame_h,
        x_offset=-12,
        y_offset=-18,
        text=f"{DOT_MEANS}  ·  Bin width: {bin_width:g} {unit}".rstrip(),
        text_align="right",
        text_baseline="top",
        text_font_size="32pt",
        text_color=INK_MUTED,
    )
)

p.add_tools(
    HoverTool(renderers=p.select(name="dots"), tooltips=[(DEPOT, f"@{{{DEPOT}}}"), (TURNAROUND, f"@{{{TURNAROUND}}}")])
)

# Style
p.title.text_font_size = f"{min(50, round(50 * 67 / len(title)))}pt"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 2
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.major_tick_line_width = 2
p.xaxis.minor_tick_line_color = None
p.xaxis.ticker.desired_num_ticks = 12
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Save
output_file(f"plot-{THEME}.html", title=title)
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
