""" anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import math
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, DatetimeTickFormatter, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WINDOW_SHARE = 0.03  # width of the magnified window as a share of the x span
WINDOW_LEAD = 0.08  # share of the window that lies before the sharpest jump
X_POS = "x position (numeric)"  # helper column: x as milliseconds for a time axis, else x itself
MINUTE_MS = 60_000
TIME_STEPS_MS = [m * MINUTE_MS for m in (1, 2, 5, 10, 15, 30, 60, 120, 180, 360, 720)]


def nice_step(span, max_ticks):
    """Smallest 1-2-5 step that puts at most max_ticks ticks across span."""
    raw = span / max_ticks
    base = 10 ** math.floor(math.log10(raw))
    return next(m * base for m in (1, 2, 5, 10) if m * base >= raw)


# Columns: set these to your table's column names
TIME = "Time of day"  # role: x
PRESSURE = "Mains pressure (bar)"  # role: y
ZONE = "Pressure zone"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("mains_pressure.csv")
np.random.seed(42)
minutes = np.arange(0, 24 * 60)
hours = minutes / 60
demand = (
    0.9 * np.exp(-(((hours - 7.6) / 1.1) ** 2))
    + 0.45 * np.exp(-(((hours - 12.8) / 2.2) ** 2))
    + 0.75 * np.exp(-(((hours - 19.4) / 1.7) ** 2))
)
switch = 5.5 * 60  # booster pumps change from night to day mode at 05:30
since = np.clip(minutes - switch, 0, None)
on = minutes >= switch
frames = []
for zone, base, swing, step, surge, lag in [
    ("Hillside zone", 4.35, 0.72, 0.22, 0.30, 0.0),
    ("Riverside zone", 4.05, 0.55, 0.16, 0.19, 0.8),
]:
    ringing = surge * np.exp(-since / 6.5) * np.sin(2 * np.pi * (since - lag) / 4.2) * on
    frames.append(
        pd.DataFrame(
            {
                TIME: pd.Timestamp("2025-03-12") + pd.to_timedelta(minutes, unit="min"),
                PRESSURE: base - swing * demand + step * on + ringing + np.random.normal(0, 0.012, minutes.size),
                ZONE: zone,
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
is_time = pd.api.types.is_datetime64_any_dtype(df[TIME])
xs_all = (df[TIME] - pd.Timestamp(0)) / pd.Timedelta(milliseconds=1) if is_time else df[TIME].astype(float)
data = df.copy()
data[X_POS] = xs_all.to_numpy()
data = data.sort_values(X_POS, kind="stable")
zones = list(df[ZONE].unique())

x_min, x_max = float(data[X_POS].min()), float(data[X_POS].max())
x_span = x_max - x_min
y_min, y_max = float(data[PRESSURE].min()), float(data[PRESSURE].max())
y_span = y_max - y_min

# Window: starts just before the sharpest step between neighbouring rows of any series
jumps = data.groupby(ZONE, sort=False)[PRESSURE].diff().abs()
event_x = float(data.loc[jumps.idxmax(), X_POS]) if jumps.notna().any() else x_min + 0.25 * x_span
win_w = WINDOW_SHARE * x_span
wx0 = max(x_min, event_x - WINDOW_LEAD * win_w)
wx1 = min(x_max, wx0 + win_w)
inside = data[(data[X_POS] >= wx0) & (data[X_POS] <= wx1)]
in_lo, in_hi = float(inside[PRESSURE].min()), float(inside[PRESSURE].max())
in_pad = 0.12 * max(in_hi - in_lo, 0.02 * y_span, 1e-9)
wy0, wy1 = in_lo - in_pad, in_hi + in_pad

# Inset: sits in room added above the data, on an opaque elevated fill
ix0, ix1 = x_min + 0.36 * x_span, x_min + 0.90 * x_span
iy0, iy1 = y_max + 0.22 * y_span, y_max + 1.45 * y_span
x_range = Range1d(x_min - 0.012 * x_span, x_max + 0.012 * x_span)
y_range = Range1d(min(y_min, wy0) - 0.06 * y_span, iy1 + 0.22 * y_span)


def to_inset(x, y):
    """Map window coordinates onto the inset rectangle in main-plot coordinates."""
    return ix0 + (x - wx0) / (wx1 - wx0) * (ix1 - ix0), iy0 + (y - wy0) / (wy1 - wy0) * (iy1 - iy0)


title = "Water Mains Pressure Over One Day · line-zoomed-inset · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=TIME,
    y_axis_label=PRESSURE,
    x_axis_type="datetime" if is_time else "linear",
    x_range=x_range,
    y_range=y_range,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Main lines
for i, zone in enumerate(zones):
    rows = data[data[ZONE] == zone]
    p.line(
        x=X_POS,
        y=PRESSURE,
        source=ColumnDataSource(rows),
        color=IMPRINT_PALETTE[i],
        line_width=4,
        legend_label=str(zone),
    )

# Frame around the window, connectors, and the inset background with its border
p.quad(left=wx0, right=wx1, bottom=wy0, top=wy1, fill_alpha=0, line_color=INK_MUTED, line_width=2.5)
p.quad(left=ix0, right=ix1, bottom=iy0, top=iy1, fill_color=ELEVATED_BG, line_color=INK_MUTED, line_width=2.5)
p.segment(
    x0=[wx0, wx1], y0=[wy1, wy0], x1=[ix0, ix1], y1=[iy1, iy0], line_color=INK_MUTED, line_width=2, line_alpha=0.9
)

# Inset ticks: x labels on top, y labels on the right, clear of both connectors
if is_time:
    x_step = next((s for s in TIME_STEPS_MS if (wx1 - wx0) / s <= 6), TIME_STEPS_MS[-1])
else:
    x_step = nice_step(wx1 - wx0, 6)
y_step = nice_step(wy1 - wy0, 5)
x_ticks = np.arange(math.ceil(wx0 / x_step) * x_step, wx1 + 1e-9 * x_step, x_step)
y_ticks = np.arange(math.ceil(wy0 / y_step) * y_step, wy1 + 1e-9 * y_step, y_step)
y_dec = max(0, -math.floor(math.log10(y_step)))
x_dec = max(0, -math.floor(math.log10(x_step)))
x_labels = (
    [pd.Timestamp(int(t), unit="ms").strftime("%H:%M") for t in x_ticks]
    if is_time
    else [f"{t:.{x_dec}f}" for t in x_ticks]
)
gx, _ = to_inset(x_ticks, wy0)
_, gy = to_inset(wx0, y_ticks)
p.segment(x0=gx, y0=iy0, x1=gx, y1=iy1, line_color=INK, line_alpha=0.10, line_width=1.5)
p.segment(x0=ix0, y0=gy, x1=ix1, y1=gy, line_color=INK, line_alpha=0.10, line_width=1.5)
p.text(
    x=gx,
    y=[iy1] * len(gx),
    text=x_labels,
    text_align="center",
    text_baseline="bottom",
    y_offset=-10,
    text_font_size="30pt",
    text_color=INK_SOFT,
)
p.text(
    x=[ix1] * len(gy),
    y=gy,
    text=[f"{v:.{y_dec}f}" for v in y_ticks],
    text_align="left",
    text_baseline="middle",
    x_offset=14,
    text_font_size="30pt",
    text_color=INK_SOFT,
)

# Inset lines: the same rows, interpolated onto the window edges so each runs edge to edge
for i, zone in enumerate(zones):
    rows = data[data[ZONE] == zone].dropna(subset=[X_POS, PRESSURE])
    if rows.empty:
        continue
    keep = rows[(rows[X_POS] > wx0) & (rows[X_POS] < wx1)][X_POS].to_numpy()
    seg_x = np.concatenate([[wx0], keep, [wx1]])
    seg_y = np.interp(seg_x, rows[X_POS].to_numpy(), rows[PRESSURE].to_numpy())
    seg_y = np.clip(seg_y, wy0, wy1)
    mx, my = to_inset(seg_x, seg_y)
    p.line(x=mx, y=my, color=IMPRINT_PALETTE[i], line_width=4)

# Style
p.title.text_font_size = f"{round(50 * 67 / len(title))}pt" if len(title) > 67 else "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
if is_time:
    p.xaxis.formatter = DatetimeTickFormatter(hours="%H:%M", days="%H:%M", minutes="%H:%M")

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_color = INK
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
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

if len(zones) > 1:
    p.legend.location = "top_left"
    p.legend.title = ZONE
    p.legend.label_text_font_size = "34pt"
    p.legend.title_text_font_size = "34pt"
    p.legend.glyph_height = 40
    p.legend.glyph_width = 60
    p.legend.label_standoff = 16
    p.legend.spacing = 12
    p.legend.padding = 20
    p.legend.margin = 30
    p.legend.background_fill_color = ELEVATED_BG
    p.legend.border_line_color = INK_SOFT
    p.legend.label_text_color = INK_SOFT
    p.legend.title_text_color = INK
else:
    p.legend.visible = False

# Save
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
