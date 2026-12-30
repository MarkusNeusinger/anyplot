""" anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-30
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import column, gridplot
from bokeh.models import ColumnDataSource, LinearAxis, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MEASURES = ["Average Power (W)", "Heart Rate (bpm)", "Speed (km/h)", "Climb (m)"]  # role: variable_
ROUTE = "Route"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("rides.csv")
rng = np.random.default_rng(42)
routes = ["Valley Road", "Hill Road", "Mountain Pass"]
climb_mean = [200, 850, 1650]
climb_sd = [40, 110, 230]
power_mean = [185, 175, 165]
n_rides = 50
parts = []
for route, c_mean, c_sd, p_mean in zip(routes, climb_mean, climb_sd, power_mean, strict=True):
    power = np.clip(rng.normal(p_mean, 24, n_rides), 120, 230)
    climb = np.maximum(rng.normal(c_mean, c_sd, n_rides), 20)
    heart_rate = np.clip(122 + 0.36 * (power - 120) + 0.004 * climb + rng.normal(0, 3, n_rides), 120, 170)
    speed = np.clip(28 + 0.035 * (power - 120) - 0.0065 * climb + rng.normal(0, 0.6, n_rides), 15, 32)
    parts.append(pd.DataFrame({ROUTE: route, **dict(zip(MEASURES, [power, heart_rate, speed, climb], strict=True))}))
df = pd.concat(parts, ignore_index=True)

# Plot: reads only df and the constants above
species = [str(s) for s in df[ROUTE].unique()]
n_vars = len(MEASURES)

# Canvas: 2400 x 2400 = title strip + a grid of equally sized plot frames
CANVAS = 2400
TITLE_H = 115
PAD = 15  # border of an interior cell
LEFT_B = 195  # left border of the first column: tick labels + axis title
BOTTOM_B = 165  # bottom border of the last row: tick labels + axis title
frame_w = (CANVAS - LEFT_B - PAD - (n_vars - 1) * 2 * PAD - PAD) // n_vars
frame_h = (CANVAS - TITLE_H - (n_vars + 1) * PAD - (n_vars - 1) * PAD - BOTTOM_B + PAD) // n_vars

# One range per variable, shared by every cell that shows it, padded a little beyond the data
ranges = []
for name in MEASURES:
    lo, hi = df[name].min(), df[name].max()
    margin = (hi - lo) * 0.06
    ranges.append(Range1d(lo - margin, hi + margin))

grid = []
for i in range(n_vars):
    row = []
    for j in range(n_vars):
        first_col = j == 0
        last_row = i == n_vars - 1
        if i == j:
            counts = [
                np.histogram(df.loc[df[ROUTE] == sp, MEASURES[i]], bins=18, range=(ranges[i].start, ranges[i].end))[0]
                for sp in species
            ]
            y_range = Range1d(0, max(c.max() for c in counts) * 1.8)
        else:
            y_range = ranges[i]
        p = figure(
            frame_width=frame_w,
            frame_height=frame_h,
            x_range=ranges[j],
            y_range=y_range,
            x_axis_label=MEASURES[j] if last_row else None,
            y_axis_label=MEASURES[i] if first_col and i != j else None,
            toolbar_location=None,
            tools="",
            min_border_left=LEFT_B if first_col else PAD,
            min_border_right=PAD,
            min_border_top=PAD,
            min_border_bottom=BOTTOM_B if last_row else PAD,
        )

        if i == j:
            # Diagonal: one histogram per species, faint fill and solid outline so each species stays readable
            edges = np.linspace(ranges[i].start, ranges[i].end, 19)
            for k, sp in enumerate(species):
                p.quad(
                    top=counts[k],
                    bottom=0,
                    left=edges[:-1],
                    right=edges[1:],
                    fill_color=IMPRINT_PALETTE[k % len(IMPRINT_PALETTE)],
                    fill_alpha=0.25,
                    line_color=IMPRINT_PALETTE[k % len(IMPRINT_PALETTE)],
                    line_width=3,
                    legend_label=sp,
                )
        else:
            for k, sp in enumerate(species):
                rows = ColumnDataSource(df[df[ROUTE] == sp])
                p.scatter(
                    x=MEASURES[j],
                    y=MEASURES[i],
                    source=rows,
                    size=9,
                    fill_color=IMPRINT_PALETTE[k % len(IMPRINT_PALETTE)],
                    fill_alpha=0.8,
                    line_color=None,
                )

        if i == j and first_col:
            # The count axis is hidden below; a second left axis carries this row's variable ticks
            p.extra_y_ranges = {"variable": ranges[i]}
            p.add_layout(LinearAxis(y_range_name="variable", axis_label=MEASURES[i]), "left")

        # Chrome
        p.background_fill_color = PAGE_BG
        p.border_fill_color = PAGE_BG
        p.outline_line_color = INK_SOFT
        p.outline_line_alpha = 0.5
        p.outline_line_width = 1.5
        for axis in (p.xaxis, p.yaxis):
            axis.axis_label_text_color = INK
            axis.axis_label_text_font_size = "26pt"
            axis.axis_label_text_font_style = "normal"
            axis.major_label_text_color = INK_SOFT
            axis.major_label_text_font_size = "26pt"
            axis.axis_line_color = INK_SOFT
            axis.major_tick_line_color = INK_SOFT
            axis.minor_tick_line_color = None
            axis.ticker.desired_num_ticks = 4
        p.xgrid.grid_line_color = INK
        p.ygrid.grid_line_color = INK
        p.xgrid.grid_line_alpha = 0.12
        p.ygrid.grid_line_alpha = 0.12

        # Variable names and ticks only along the left and bottom edges
        p.xaxis.visible = last_row
        p.yaxis.visible = first_col
        if i == j and first_col:
            p.yaxis[0].visible = False

        # One legend for the whole grid, in the top-left cell
        if i == 0 and j == 0:
            p.legend.location = "top_left"
            p.legend.background_fill_color = ELEVATED_BG
            p.legend.border_line_color = INK_SOFT
            p.legend.label_text_color = INK
            p.legend.label_text_font_size = "22pt"
            p.legend.title = ROUTE
            p.legend.title_text_color = INK
            p.legend.title_text_font_size = "22pt"
            p.legend.glyph_height = 28
            p.legend.glyph_width = 28
            p.legend.label_standoff = 10
            p.legend.spacing = 6
            p.legend.padding = 12
            p.legend.margin = 14
        elif i == j:
            p.legend.visible = False

        row.append(p)
    grid.append(row)

title = figure(
    width=CANVAS,
    height=TITLE_H,
    title="Bicycle Rides · scatter-matrix · python · bokeh · anyplot.ai",
    toolbar_location=None,
    tools="",
    min_border=0,
)
title.title.text_font_size = "40pt"
title.title.text_color = INK
title.title.offset = 24
title.background_fill_color = PAGE_BG
title.border_fill_color = PAGE_BG
title.outline_line_color = None
title.axis.visible = False
title.grid.visible = False
layout = column(title, gridplot(grid, toolbar_location=None, merge_tools=False), margin=0, spacing=0)

# Save
output_file(f"plot-{THEME}.html")
save(layout)

W, H = CANVAS, CANVAS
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
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];"
    "document.body.style.margin = '0';",
    PAGE_BG,
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
