"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import math
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d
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

# Imprint sequential ramp, marks stops (colored lines on the page), sampled at 256 even steps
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


STEEP_NAME = "dark blue" if THEME == "light" else "pale blue"
IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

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
    (21.0, "Falbgrat"),
    (44.1, "Talbach"),
    (54.6, "Westgrat"),
    (79.7, "Mittelalp"),
    (103.2, "Gipfelhorn"),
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
x_drawn_span = 1.2 * x_span  # the drawn x range adds 10 % of the span on each side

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

# One terrain fill from the profile down to the axis
p.varea(x=DISTANCE, y1=y_floor, y2=ELEVATION, source=source, fill_color=PRIMARY, fill_alpha=0.18)

# Slope-colored profile line
p.multi_line(xs=seg_xs, ys=seg_ys, line_color=seg_colors, line_width=5, line_alpha=0.95)

# Invisible line on the samples: the hover target of the profile (landmarks have their own tooltip below)
profile_hit = p.line(x=DISTANCE, y=ELEVATION, source=source, line_alpha=0, line_width=20)
p.add_tools(
    HoverTool(
        renderers=[profile_hit],
        tooltips=[
            (DISTANCE, f"@{{{DISTANCE}}}{{0.0}}"),
            (ELEVATION, f"@{{{ELEVATION}}}{{0}}"),
            (SLOPE, f"@{{{SLOPE}}}{{0.0}}"),
        ],
        mode="vline",
    )
)
landmark_hits = []

# Landmarks: vertical marker up to its label, label clear of the profile, dot on the profile; the highest gets a star
LABEL_REACH = 6.0  # km either side of a landmark that its label may span
LABEL_GAP = 35  # px between the highest profile point under a label and the label
marks = df[df[LANDMARK].notna()]
peak_pos = int(np.argmax(marks[ELEVATION].to_numpy()))
last = len(marks) - 1
for i, (lm_dist, lm_elev, lm_name) in enumerate(zip(marks[DISTANCE], marks[ELEVATION], marks[LANDMARK], strict=True)):
    align, x_off = "center", 0
    lo, hi = lm_dist - LABEL_REACH, lm_dist + LABEL_REACH
    if i == 0:
        align, x_off = "left", 10
        lm_name = marks[START_NAME].iloc[0]
        lo, hi = lm_dist, lm_dist + 2 * LABEL_REACH
    elif i == last:
        align, x_off = "right", -50
        lm_name = marks[END_NAME].iloc[-1]
        lo, hi = lm_dist - 2 * LABEL_REACH, lm_dist
    label_y = float(np.nanmax(elevation[(distance >= lo) & (distance <= hi)]))
    p.segment(
        x0=[lm_dist],
        y0=[y_floor],
        x1=[lm_dist],
        y1=[label_y],
        line_color=INK_SOFT,
        line_width=2,
        line_alpha=0.4,
        line_dash="dashed",
    )
    lm_rounded = round(lm_elev)
    p.add_layout(
        Label(
            x=lm_dist,
            y=label_y,
            text=f"{lm_name}\n{lm_rounded} m",
            text_font_size="28pt",
            text_color=INK,
            text_font_style="bold",
            text_align=align,
            x_offset=x_off,
            y_offset=LABEL_GAP,
        )
    )

    is_peak = i == peak_pos
    landmark_hits.append(
        p.scatter(
            x=DISTANCE,
            y=ELEVATION,
            size=50 if is_peak else 22,
            fill_color=PEAK_COLOR if is_peak else SECONDARY,
            line_color=PAGE_BG,
            line_width=3,
            marker="star" if is_peak else "circle",
            source=ColumnDataSource({DISTANCE: [lm_dist], ELEVATION: [lm_elev], LANDMARK: [lm_name]}),
        )
    )

p.add_tools(
    HoverTool(
        renderers=landmark_hits,
        tooltips=[(LANDMARK, f"@{{{LANDMARK}}}"), (ELEVATION, f"@{{{ELEVATION}}}{{0}}")],
        mode="mouse",
    )
)

# Annotation notes; the exaggeration is the ratio of metres per pixel on x to metres per pixel on y,
# over the ranges as drawn, with the empty stretches left and right of the profile
FRAME_W = 3200 - 180 - 300  # canvas minus the left and right borders
FRAME_H = 1800 - 110 - 160  # canvas minus the top and bottom borders
exaggeration = (x_drawn_span * 1000 / FRAME_W) / ((elev_max * 1.22 - y_floor) / FRAME_H)
p.add_layout(
    Label(
        x=x_min + 0.04 * x_span,
        y=elev_max * 1.145,
        text=f"Note: Vertical exaggeration ~{exaggeration:.0f}×",
        text_font_size="26pt",
        text_color=INK_MUTED,
        text_font_style="italic",
    )
)
p.add_layout(
    Label(
        x=x_min + 0.04 * x_span,
        y=elev_max * 1.09,
        text=f"Profile color: flat (green) → steep ({STEEP_NAME})",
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

p.x_range = Range1d(x_min - 0.1 * x_span, x_min + 1.1 * x_span)  # the default 10 % padding, explicit
p.y_range.start = y_floor
p.y_range.end = elev_max * 1.22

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
