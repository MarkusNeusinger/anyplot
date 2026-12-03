""" anyplot.ai
scatter-connected-temporal: Connected Scatter Plot with Temporal Path
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, Label, LinearColorMapper, NumeralTickFormatter
from bokeh.plotting import figure
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (points and lines on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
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


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
ANYPLOT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
YEAR = "Year"  # role: time
UNEMPLOYMENT = "Unemployment Rate (%)"  # role: x
INFLATION = "Inflation Rate (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("phillips.csv")
# US unemployment rate vs CPI inflation rate, 1990-2023, one row per year in time order
df = pd.DataFrame(
    {
        YEAR: list(range(1990, 2024)),
        UNEMPLOYMENT: [5.6, 6.8, 7.5, 6.9, 6.1, 5.6, 5.4, 4.9, 4.5, 4.2]  # 1990s recovery
        + [4.0, 4.7, 5.8, 6.0, 5.5, 5.1, 4.6, 4.6, 5.8, 9.3]  # 2000s + GFC
        + [9.6, 8.9, 8.1, 7.4, 6.2, 5.3, 4.9, 4.4, 3.9, 3.7]  # 2010s recovery
        + [8.1, 5.4, 3.6, 3.6],  # COVID + recovery
        INFLATION: [5.4, 4.2, 3.0, 3.0, 2.6, 2.8, 3.0, 2.3, 1.6, 2.2]  # 1990s
        + [3.4, 2.8, 1.6, 2.3, 2.7, 3.4, 3.2, 2.8, 3.8, -0.4]  # 2000s
        + [1.6, 3.2, 2.1, 1.5, 1.6, 0.1, 1.3, 2.1, 2.4, 1.8]  # 2010s
        + [1.2, 4.7, 8.0, 4.1],  # 2020s
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(YEAR).reset_index(drop=True)
n = len(df)
xs_all = df[UNEMPLOYMENT].to_numpy()
ys_all = df[INFLATION].to_numpy()
years = df[YEAR].to_numpy()
frac = (years - years.min()) / (years.max() - years.min())

# Axis limits a little outside the data
x_pad = 0.08 * (xs_all.max() - xs_all.min())
y_pad = 0.08 * (ys_all.max() - ys_all.min())
x_lo, x_hi = xs_all.min() - x_pad, xs_all.max() + x_pad
y_lo, y_hi = ys_all.min() - y_pad, ys_all.max() + y_pad

W, H = 3200, 1800
BORDER_L, BORDER_R, BORDER_T, BORDER_B = 180, 80, 110, 160

source = ColumnDataSource(df)
color_mapper = LinearColorMapper(palette=ANYPLOT_SEQ256, low=float(years.min()), high=float(years.max()))

p = figure(
    width=W,
    height=H,
    title="US Phillips Curve Dynamics (1990–2023) · scatter-connected-temporal · python · bokeh · anyplot.ai",
    x_axis_label=UNEMPLOYMENT,
    y_axis_label=INFLATION,
    toolbar_location=None,
    x_range=(x_lo, x_hi),
    y_range=(y_lo, y_hi),
    min_border_bottom=BORDER_B,
    min_border_left=BORDER_L,
    min_border_top=BORDER_T,
    min_border_right=BORDER_R,
)

# Connecting segments: colour from the ramp, width grows with time, opaque so the ramp keeps its contrast
seg_frac = frac[:-1]
line_source = ColumnDataSource(
    data={
        "xs": [[xs_all[i], xs_all[i + 1]] for i in range(n - 1)],
        "ys": [[ys_all[i], ys_all[i + 1]] for i in range(n - 1)],
        "colors": [ramp_color(SEQ_MARKS, f) for f in seg_frac],
        "widths": 3.0 + 3.0 * seg_frac,
    }
)
p.multi_line(xs="xs", ys="ys", source=line_source, line_width="widths", line_color="colors")

# Markers coloured by year
p.scatter(
    x=UNEMPLOYMENT,
    y=INFLATION,
    source=source,
    size=20,
    color=transform(YEAR, color_mapper),
    line_color=INK,
    line_width=2,
)

# Colour bar: year -> colour
color_bar = ColorBar(
    color_mapper=color_mapper,
    location=(0, 0),
    title=YEAR,
    title_text_font_size="34pt",
    title_text_color=INK_SOFT,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    label_standoff=14,
    width=34,
    padding=24,
    formatter=NumeralTickFormatter(format="0"),
    major_tick_line_color=None,
    bar_line_color=None,
    ticker=BasicTicker(desired_num_ticks=5),
    background_fill_color=PAGE_BG,
)
p.add_layout(color_bar, "right")

# Labelled years, chosen by rule: start, end, inflation peak and low, unemployment peak, biggest one-year jump
jump = np.abs(np.diff(xs_all, prepend=xs_all[0]))
targets = {0: ("", " ▸"), n - 1: ("◂ ", "")}
for idx in (int(np.argmax(ys_all)), int(np.argmin(ys_all)), int(np.argmax(xs_all)), int(np.argmax(jump))):
    targets.setdefault(idx, ("", ""))

# Place each label in the free spot with the fewest collisions, measured in screen pixels
FRAME_W = W - BORDER_L - BORDER_R - 230  # colour bar and its labels take the right side
FRAME_H = H - BORDER_T - BORDER_B
px = (xs_all - x_lo) / (x_hi - x_lo) * FRAME_W
py = (ys_all - y_lo) / (y_hi - y_lo) * FRAME_H
path_pts = np.vstack(
    [np.linspace((px[i], py[i]), (px[i + 1], py[i + 1]), 60) for i in range(n - 1)]
)  # dense samples along every segment
TEXT_H, CHAR_W, GAP = 38, 24, 14
placed = []
for idx, (before, after) in targets.items():
    text = f"{before}{years[idx]}{after}"
    tw = CHAR_W * len(text)
    options = [(dx, dy) for dx in (-tw - GAP, GAP, -tw / 2) for dy in (GAP, -TEXT_H - GAP)] + [
        (-tw - GAP - 4, -TEXT_H / 2),
        (GAP + 4, -TEXT_H / 2),
    ]
    best = None
    for dx, dy in options:
        x0, y0 = px[idx] + dx, py[idx] + dy
        x1, y1 = x0 + tw, y0 + TEXT_H
        pad = 8
        on_path = np.sum(
            (path_pts[:, 0] > x0 - pad)
            & (path_pts[:, 0] < x1 + pad)
            & (path_pts[:, 1] > y0 - pad)
            & (path_pts[:, 1] < y1 + pad)
        )
        on_mark = np.sum((px > x0 - 14) & (px < x1 + 14) & (py > y0 - 14) & (py < y1 + 14))
        on_label = sum(
            1 for a0, b0, a1, b1 in placed if x0 < a1 + pad and x1 > a0 - pad and y0 < b1 + pad and y1 > b0 - pad
        )
        outside = (x0 < 0) + (x1 > FRAME_W) + (y0 < 0) + (y1 > FRAME_H)
        score = on_path + 400 * (on_mark - 1) + 5000 * on_label + 5000 * outside
        if best is None or score < best[0]:
            best = (score, dx, dy, x0, y0, x1, y1)
    _, dx, dy, x0, y0, x1, y1 = best
    placed.append((x0, y0, x1, y1))
    p.add_layout(
        Label(
            x=xs_all[idx],
            y=ys_all[idx],
            text=text,
            text_font_size="26pt",
            text_color=INK_SOFT,
            text_font_style="bold",
            x_offset=float(dx),
            y_offset=float(dy),
        )
    )

# Style
p.title.text_font_size = "35pt"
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
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save interactive HTML, then screenshot it with headless Chrome at the exact canvas size
output_file(f"plot-{THEME}.html")
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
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
