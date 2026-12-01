""" anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 78/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
PRIMARY, SECONDARY, PEAK_COLOR = IMPRINT_PALETTE[0], IMPRINT_PALETTE[2], IMPRINT_PALETTE[3]

# Imprint sequential ramp, marks stops: green (flat) → blue (steep), sampled at 256 even steps
SEQ_MARKS = [(0.0, "#009E73"), (1.0, "#4467A3")]
IMPRINT_SEQ256 = [
    "#"
    + "".join(
        f"{round(int(SEQ_MARKS[0][1][i : i + 2], 16) * (1 - k / 255) + int(SEQ_MARKS[1][1][i : i + 2], 16) * k / 255):02X}"
        for i in (1, 3, 5)
    )
    for k in range(256)
]

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Alpine hiking trail (120 km) sampled every 250 m, with 7 landmarks on their nearest samples
np.random.seed(42)
n_points = 480
distance = np.linspace(0, 120, n_points)

elevation = np.full(n_points, 800, dtype=float)
elevation += 600 * np.sin(distance * np.pi / 40) ** 2
elevation += 400 * np.sin(distance * np.pi / 25 + 1.2) ** 2
elevation += 300 * np.sin(distance * np.pi / 60 + 0.5)
elevation += 120 * np.sin(distance * np.pi / 8)
elevation += 80 * np.sin(distance * np.pi / 3.5 + 2.0)
elevation += np.convolve(np.random.randn(n_points + 20) * 30, np.ones(20) / 20, mode="valid")[:n_points]
elevation = np.maximum(elevation, 450)

landmarks = [
    (0.0, "Bergdorf"),
    (18.5, "Hochalm"),
    (38.0, "Westgrat"),
    (55.0, "Talbach"),
    (72.0, "Mittelalp"),
    (92.0, "Gipfelhorn"),
    (120.0, "Waldenfels"),
]
landmark_names = np.full(n_points, None, dtype=object)
for lm_dist, lm_name in landmarks:
    landmark_names[np.abs(distance - lm_dist).argmin()] = lm_name

df = pd.DataFrame(
    {
        DISTANCE: distance,
        ELEVATION: elevation,
        START_NAME: landmarks[0][1],
        END_NAME: landmarks[-1][1],
        LANDMARK: landmark_names,
    }
)

# Plot: reads only df and the constants above
distance = df[DISTANCE].to_numpy()
elevation = df[ELEVATION].to_numpy()
n_points = len(df)
elev_min = float(np.nanmin(elevation))
elev_max = float(np.nanmax(elevation))
y_floor = max(0, elev_min - 100)
x_min = float(np.nanmin(distance))
x_span = float(np.nanmax(distance)) - x_min

# Slope-colored line segments: colour follows the local steepness
abs_slope = np.abs(np.gradient(elevation, distance))
slope_95 = float(np.nanpercentile(abs_slope, 95))
seg_colors = [
    IMPRINT_SEQ256[int(np.clip(s / slope_95, 0, 1) * 255)] if np.isfinite(s / slope_95) else "rgba(0,0,0,0)"
    for s in abs_slope[:-1]
]
seg_xs = [[distance[i], distance[i + 1]] for i in range(n_points - 1)]
seg_ys = [[elevation[i], elevation[i + 1]] for i in range(n_points - 1)]

SLOPE = "Slope (m/km)"
source = ColumnDataSource(df)
source.add(abs_slope, SLOPE)

# Title scaled to its length (n=75 chars → 45pt)
title_str = "Alpine Trail Profile · area-elevation-profile · python · bokeh · anyplot.ai"
title_fontsize = f"{max(34, round(50 * 67 / len(title_str)))}pt"

p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_axis_label=DISTANCE,
    y_axis_label=ELEVATION,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=300,  # extra room for the right-edge landmark label
)

# Layered terrain fills: green terrain over a blue depth layer
p.varea(x=DISTANCE, y1=y_floor, y2=ELEVATION, source=source, fill_color=PRIMARY, fill_alpha=0.18)
p.varea(x=distance, y1=y_floor, y2=(elevation + y_floor) / 2, fill_color=SECONDARY, fill_alpha=0.12)

# Slope-colored profile line
p.multi_line(xs=seg_xs, ys=seg_ys, line_color=seg_colors, line_width=5, line_alpha=0.95)

p.add_tools(
    HoverTool(
        tooltips=[
            (DISTANCE, f"@{{{DISTANCE}}}{{0.0}}"),
            (ELEVATION, f"@{{{ELEVATION}}}{{0}}"),
            (SLOPE, f"@{{{SLOPE}}}{{0.0}}"),
        ],
        mode="vline",
    )
)

# Landmarks: vertical marker, label with elevation, dot on the profile; the highest gets an ochre star
marks = df[df[LANDMARK].notna()]
peak_pos = int(np.argmax(marks[ELEVATION].to_numpy()))
for i, (lm_dist, lm_elev, lm_name) in enumerate(zip(marks[DISTANCE], marks[ELEVATION], marks[LANDMARK], strict=True)):
    p.add_layout(
        Span(
            location=lm_dist, dimension="height", line_color=INK_SOFT, line_width=2, line_alpha=0.3, line_dash="dashed"
        )
    )

    align, x_off = "center", 0
    if i == 0:
        align, x_off = "left", 10
        lm_name = marks[START_NAME].iloc[0]
    elif i == len(marks) - 1:
        align, x_off = "right", -50
        lm_name = marks[END_NAME].iloc[-1]
    p.add_layout(
        Label(
            x=lm_dist,
            y=lm_elev,
            text=f"{lm_name}\n{int(lm_elev)} m",
            text_font_size="28pt",
            text_color=INK,
            text_font_style="bold",
            text_align=align,
            x_offset=x_off,
            y_offset=45,
        )
    )

    is_peak = i == peak_pos
    p.scatter(
        x=[lm_dist],
        y=[lm_elev],
        size=30 if is_peak else 22,
        fill_color=PEAK_COLOR if is_peak else SECONDARY,
        line_color=PAGE_BG,
        line_width=3,
        marker="star" if is_peak else "circle",
    )

# Annotation notes
p.add_layout(
    Label(
        x=x_min + 0.04 * x_span,
        y=elev_max * 1.08,
        text="Note: Vertical exaggeration ~10×",
        text_font_size="26pt",
        text_color=INK_MUTED,
        text_font_style="italic",
    )
)
p.add_layout(
    Label(
        x=x_min + 0.04 * x_span,
        y=elev_max * 1.03,
        text="Profile color: green (flat) → blue (steep)  [Imprint sequential]",
        text_font_size="26pt",
        text_color=INK_MUTED,
        text_font_style="italic",
    )
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = title_fontsize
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
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2

# Grid — y-axis only, subtle
p.xgrid.grid_line_alpha = 0
p.ygrid.grid_line_alpha = 0.12
p.ygrid.grid_line_dash = [4, 4]
p.ygrid.grid_line_color = INK

p.y_range.start = y_floor
p.y_range.end = elev_max * 1.15

# Save — HTML artifact + headless Chrome screenshot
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
# CDP override forces the exact W×H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme colour so no light edge line shows through the anti-aliased canvas border
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
