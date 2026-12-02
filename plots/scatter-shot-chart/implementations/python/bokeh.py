"""anyplot.ai
scatter-shot-chart: Basketball Shot Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from bokeh.resources import CDN
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette / anyplot style guide
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Court surface and lines — neutral, theme-adaptive
COURT_FLOOR = "#EDE8DC" if THEME == "light" else "#242420"
COURT_LINE = INK_SOFT
HOOP_COLOR = "#BD8233"  # Imprint position 4 (ochre, the rim)

# Constants
# Semantic exception of the style guide: made = good/pass → green, missed = bad/fail → red;
# the marker shape (filled circle vs. open X) repeats the outcome for color-vision deficiency.
MADE = "Made"  # the outcome label that counts as a made shot
OUTCOME_STYLE = {
    MADE: {"color": "#009E73", "marker": "circle", "filled": True},
    "Missed": {"color": "#AE3030", "marker": "x", "filled": False},
}
# NBA half-court, in feet, measured from the basket center (0, 0)
BASELINE_Y = -5.25  # baseline sits 5.25 ft behind the basket center
HALF_WIDTH = 25.0  # court is 50 ft wide
HALF_COURT_Y = BASELINE_Y + 47.0  # court is 47 ft deep
BACKBOARD_Y = -4.0
LANE_HALF_WIDTH = 8.0  # paint is 16 ft wide
FT_LINE_Y = BASELINE_Y + 19.0  # free-throw line, 19 ft from the baseline
FT_RADIUS = 6.0
RESTRICTED_RADIUS = 4.0
HOOP_RADIUS = 0.75
THREE_TOP = 23.75  # three-point distance at the top of the arc
THREE_CORNER = 22.0  # three-point distance in the corners
# Where each zone's efficiency label sits on the court (feet from the basket)
ZONE_ANCHORS = {
    "Paint": [(-13.0, -1.0)],
    "Mid-Range": [(16.0, 3.0)],
    "Three-Point": [(0.0, 32.0)],
    "Corner 3": [(-22.0, 23.0), (22.0, 23.0)],
    "Free Throw": [(0.0, 21.0)],
}

# Columns: set these to your table's column names
X_FT = "x (ft from basket)"  # role: x
Y_FT = "y (ft from basket)"  # role: y
RESULT = "Result"  # role: made
SHOT_TYPE = "Shot type"  # role: shot_type
ZONE = "Zone"  # role: extra
DISTANCE = "Distance (ft)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("shots.csv")
np.random.seed(42)
n_shots = 350
rows = []
for _ in range(n_shots):
    zone = np.random.choice(["paint", "midrange", "three", "corner3", "ft"], p=[0.25, 0.20, 0.30, 0.10, 0.15])
    if zone == "paint":
        sx, sy = np.random.uniform(-8, 8), np.random.uniform(-3, 12)
        hit = np.random.random() < 0.55
        rows.append((sx, sy, hit, "2-pointer", "Paint"))
    elif zone == "midrange":
        sx, sy = np.random.uniform(-16, 16), np.random.uniform(5, 20)
        while np.hypot(sx, sy) > 23.0 or np.hypot(sx, sy) < 5:
            sx, sy = np.random.uniform(-16, 16), np.random.uniform(5, 20)
        hit = np.random.random() < 0.42
        rows.append((sx, sy, hit, "2-pointer", "Mid-Range"))
    elif zone == "three":
        angle, r = np.random.uniform(0.25, np.pi - 0.25), np.random.uniform(24, 28)
        sx, sy = np.clip(r * np.cos(angle), -24, 24), np.clip(r * np.sin(angle), 10, 33)
        hit = np.random.random() < 0.36
        rows.append((sx, sy, hit, "3-pointer", "Three-Point"))
    elif zone == "corner3":
        sx = np.random.choice([-1, 1]) * np.random.uniform(22.3, 24)
        sy = np.random.uniform(-4, 8.5)
        hit = np.random.random() < 0.39
        rows.append((sx, sy, hit, "3-pointer", "Corner 3"))
    else:
        sx, sy = np.random.uniform(-0.5, 0.5), np.random.uniform(13.2, 14.3)
        hit = np.random.random() < 0.78
        rows.append((sx, sy, hit, "free-throw", "Free Throw"))
df = pd.DataFrame(rows, columns=[X_FT, Y_FT, RESULT, SHOT_TYPE, ZONE])
df[RESULT] = np.where(df[RESULT], MADE, "Missed")
df[DISTANCE] = np.hypot(df[X_FT], df[Y_FT]).round(1)

# Plot
title = "scatter-shot-chart · python · bokeh · anyplot.ai"
margin = 1.5  # feet of page around the court
p = figure(
    width=2400,
    height=2400,
    title=title,
    x_range=Range1d(-HALF_WIDTH - margin, HALF_WIDTH + margin),
    y_range=Range1d(BASELINE_Y - margin, HALF_COURT_Y + margin),
    toolbar_location=None,
    match_aspect=True,
    min_border_bottom=50,
    min_border_left=60,
    min_border_top=100,
    min_border_right=60,
)

# Court floor, exactly the 50 × 47 ft half-court
p.rect(
    x=0,
    y=(BASELINE_Y + HALF_COURT_Y) / 2,
    width=2 * HALF_WIDTH,
    height=HALF_COURT_Y - BASELINE_Y,
    fill_color=COURT_FLOOR,
    line_color=None,
)

# Boundary: baseline, sidelines, half-court line
p.line(
    [-HALF_WIDTH, -HALF_WIDTH, HALF_WIDTH, HALF_WIDTH, -HALF_WIDTH],
    [BASELINE_Y, HALF_COURT_Y, HALF_COURT_Y, BASELINE_Y, BASELINE_Y],
    line_color=COURT_LINE,
    line_width=4,
)

# Paint / key area
p.line(
    [-LANE_HALF_WIDTH, -LANE_HALF_WIDTH, LANE_HALF_WIDTH, LANE_HALF_WIDTH],
    [BASELINE_Y, FT_LINE_Y, FT_LINE_Y, BASELINE_Y],
    line_color=COURT_LINE,
    line_width=3,
)

# Free-throw circle (solid top half, dashed bottom half)
theta_top = np.linspace(0, np.pi, 100)
theta_bot = np.linspace(np.pi, 2 * np.pi, 100)
p.line(FT_RADIUS * np.cos(theta_top), FT_LINE_Y + FT_RADIUS * np.sin(theta_top), line_color=COURT_LINE, line_width=3)
p.line(
    FT_RADIUS * np.cos(theta_bot),
    FT_LINE_Y + FT_RADIUS * np.sin(theta_bot),
    line_color=COURT_LINE,
    line_width=2,
    line_dash="dashed",
)

# Restricted area arc (4 ft radius from the basket) with its short lines to the baseline
p.line(
    RESTRICTED_RADIUS * np.cos(theta_top), RESTRICTED_RADIUS * np.sin(theta_top), line_color=COURT_LINE, line_width=3
)
for side in (-1, 1):
    p.line([side * RESTRICTED_RADIUS] * 2, [BASELINE_Y + 1.25, 0], line_color=COURT_LINE, line_width=3)

# Three-point arc (23.75 ft at the top, 22 ft in the corners) and its corner lines
corner_angle = np.arccos(THREE_CORNER / THREE_TOP)
theta_3pt = np.linspace(corner_angle, np.pi - corner_angle, 200)
p.line(THREE_TOP * np.cos(theta_3pt), THREE_TOP * np.sin(theta_3pt), line_color=COURT_LINE, line_width=3)
corner_y = THREE_TOP * np.sin(corner_angle)
for side in (-1, 1):
    p.line([side * THREE_CORNER] * 2, [BASELINE_Y, corner_y], line_color=COURT_LINE, line_width=3)

# Backboard, rim and the short connector between them
hoop_theta = np.linspace(0, 2 * np.pi, 50)
p.line([-3, 3], [BACKBOARD_Y, BACKBOARD_Y], line_color=INK, line_width=7)
p.line([0, 0], [BACKBOARD_Y, -HOOP_RADIUS], line_color=HOOP_COLOR, line_width=4)
p.line(HOOP_RADIUS * np.cos(hoop_theta), HOOP_RADIUS * np.sin(hoop_theta), line_color=HOOP_COLOR, line_width=6)

# Shots: one renderer per outcome, same hover fields on both
HOVER_FIELDS = [
    (RESULT, f"@{{{RESULT}}}"),
    (ZONE, f"@{{{ZONE}}}"),
    (SHOT_TYPE, f"@{{{SHOT_TYPE}}}"),
    (DISTANCE, f"@{{{DISTANCE}}}"),
]
renderers, legend_items = [], []
for i, (outcome, shots) in enumerate(df.groupby(RESULT, sort=False)):
    style = OUTCOME_STYLE.get(
        outcome, {"color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], "marker": "circle", "filled": True}
    )
    r = p.scatter(
        x=X_FT,
        y=Y_FT,
        source=ColumnDataSource(shots),
        size=16,
        marker=style["marker"],
        fill_color=style["color"] if style["filled"] else None,
        fill_alpha=0.60 if style["filled"] else 0,
        line_color=PAGE_BG if style["filled"] else style["color"],
        line_width=1.2 if style["filled"] else 3.5,
    )
    renderers.append(r)
    legend_items.append(LegendItem(label=f"{outcome} ({len(shots)})", renderers=[r]))
p.add_tools(HoverTool(renderers=renderers, tooltips=HOVER_FIELDS, point_policy="snap_to_data"))

# Legend above the court
legend = Legend(items=legend_items, location="top_center", orientation="horizontal", title=RESULT)
p.add_layout(legend, "above")
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.title_text_color = INK
p.legend.label_text_color = INK_SOFT
p.legend.glyph_width = 40
p.legend.glyph_height = 40
p.legend.label_standoff = 16
p.legend.spacing = 50
p.legend.padding = 20
p.legend.background_fill_alpha = 0.0
p.legend.border_line_color = None

# Overall FG% above the three-point label
n_made = int((df[RESULT] == MADE).sum())
p.add_layout(
    Label(
        x=0,
        y=HALF_COURT_Y - 4.0,
        text=f"FG: {n_made / len(df) * 100:.1f}%  ·  {len(df)} attempts",
        text_font_size="30pt",
        text_color=INK_MUTED,
        text_align="center",
        text_font_style="bold",
    )
)

# Zone efficiency labels: FG% over made/total
for zone, shots in df.groupby(ZONE, sort=False):
    anchors = ZONE_ANCHORS.get(zone, [(shots[X_FT].mean(), shots[Y_FT].mean())])
    for zx, zy in anchors:
        # A zone with one anchor per side reports each side's own shots
        side_shots = shots if len(anchors) == 1 else shots[np.sign(shots[X_FT]) == np.sign(zx)]
        if side_shots.empty:
            continue
        z_made = int((side_shots[RESULT] == MADE).sum())
        p.add_layout(
            Label(
                x=zx,
                y=zy,
                text=f"{z_made / len(side_shots) * 100:.0f}%",
                text_font_size="26pt",
                text_color=INK,
                text_align="center",
                text_font_style="bold",
                background_fill_color=ELEVATED_BG,
                background_fill_alpha=0.85,
            )
        )
        p.add_layout(
            Label(
                x=zx,
                y=zy - 2.0,
                text=f"{z_made}/{len(side_shots)}",
                text_font_size="22pt",
                text_color=INK_SOFT,
                text_align="center",
                background_fill_color=ELEVATED_BG,
                background_fill_alpha=0.85,
            )
        )

# Chrome — theme-adaptive
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
p.title.align = "center"

p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save — interactive HTML, then PNG via Selenium headless Chrome
output_file(f"plot-{THEME}.html")
save(p, resources=CDN)

W, H = 2400, 2400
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
# CDP override pins the exact W×H viewport regardless of browser chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no white edge shows through the canvas
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
