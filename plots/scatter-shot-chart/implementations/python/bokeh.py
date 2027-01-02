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
BACKBOARD_Y = BASELINE_Y + 4.0  # backboard stands 4 ft in front of the baseline (1.25 ft behind the basket)
LANE_HALF_WIDTH = 8.0  # paint is 16 ft wide
FT_LINE_Y = BASELINE_Y + 19.0  # free-throw line, 19 ft from the baseline
FT_RADIUS = 6.0
RESTRICTED_RADIUS = 4.0
HOOP_RADIUS = 0.75
THREE_TOP = 23.75  # three-point distance at the top of the arc
THREE_CORNER = 22.0  # three-point distance in the corners
CORNER_ANGLE = np.arccos(THREE_CORNER / THREE_TOP)  # where the arc meets the straight corner lines
CORNER_Y = THREE_TOP * np.sin(CORNER_ANGLE)
FREE_THROW = "free-throw"
# Where each zone's label sits (feet from the basket): behind the backboard, on empty floor, below the baseline
ZONE_ANCHORS = {
    "Paint": (0.0, -3.25),
    "Mid-Range": (15.0, 2.5),
    "Above the Break 3": (0.0, 30.0),
    "Left Corner 3": (-18.5, BASELINE_Y - 0.5),
    "Right Corner 3": (18.5, BASELINE_Y - 0.5),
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
# Shots per zone as (attempts, made); each zone's shots are drawn inside that zone's floor area
ZONE_TALLY = {
    "Paint": (116, 64),
    "Mid-Range": (42, 17),
    "Above the Break 3": (92, 27),
    "Left Corner 3": (20, 8),
    "Right Corner 3": (16, 5),
    "Free Throw": (64, 43),
}
rows = []
for zone, (n_zone, n_made) in ZONE_TALLY.items():
    for hit in np.random.permutation([True] * n_made + [False] * (n_zone - n_made)):
        if zone == "Paint":  # 2-pointers in the key, none behind the backboard
            sx, sy = np.random.uniform(-LANE_HALF_WIDTH, LANE_HALF_WIDTH), np.random.uniform(-0.5, 12.5)
            shot_type = "2-pointer"
        elif zone == "Mid-Range":  # 2-pointers outside the key, inside the arc
            sx, sy = np.random.uniform(-16, 16), np.random.uniform(5, 20)
            while np.hypot(sx, sy) > 23.0 or np.hypot(sx, sy) < 5 or (abs(sx) <= LANE_HALF_WIDTH and sy <= FT_LINE_Y):
                sx, sy = np.random.uniform(-16, 16), np.random.uniform(5, 20)
            shot_type = "2-pointer"
        elif zone == "Above the Break 3":  # 3-pointers beyond the arc, clear of the corner lines
            angle, r = np.random.uniform(0.25, np.pi - 0.25), np.random.uniform(24, 28)
            sx, sy = r * np.cos(angle), r * np.sin(angle)
            while abs(sx) > 24 or sy < CORNER_Y + 0.5:
                angle, r = np.random.uniform(0.25, np.pi - 0.25), np.random.uniform(24, 28)
                sx, sy = r * np.cos(angle), r * np.sin(angle)
            shot_type = "3-pointer"
        elif "Corner" in zone:  # 3-pointers between the corner line and the sideline
            side = -1 if zone.startswith("Left") else 1
            sx, sy = side * np.random.uniform(22.4, 24.3), np.random.uniform(-4.5, 8.0)
            shot_type = "3-pointer"
        else:  # free throws on the line
            sx, sy = np.random.uniform(-0.5, 0.5), np.random.uniform(13.2, 14.3)
            shot_type = FREE_THROW
        rows.append((sx, sy, hit, shot_type, zone))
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
    y_range=Range1d(BASELINE_Y - margin - 2.0, HALF_COURT_Y + margin),  # 2 ft extra below the baseline for labels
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
    p.line([side * RESTRICTED_RADIUS] * 2, [BACKBOARD_Y, 0], line_color=COURT_LINE, line_width=3)

# Three-point arc (23.75 ft at the top, 22 ft in the corners) and its corner lines
theta_3pt = np.linspace(CORNER_ANGLE, np.pi - CORNER_ANGLE, 200)
p.line(THREE_TOP * np.cos(theta_3pt), THREE_TOP * np.sin(theta_3pt), line_color=COURT_LINE, line_width=3)
for side in (-1, 1):
    p.line([side * THREE_CORNER] * 2, [BASELINE_Y, CORNER_Y], line_color=COURT_LINE, line_width=3)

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

# Field-goal percentage counts 2- and 3-pointers only; free throws get their own
is_ft = df[SHOT_TYPE] == FREE_THROW
fg_made, fg_n = int((df.loc[~is_ft, RESULT] == MADE).sum()), int((~is_ft).sum())
ft_made, ft_n = int((df.loc[is_ft, RESULT] == MADE).sum()), int(is_ft.sum())
p.add_layout(
    Label(
        x=0,
        y=HALF_COURT_Y - 4.0,
        text=(
            f"FG: {fg_made / max(fg_n, 1) * 100:.1f}% ({fg_made}/{fg_n}) · "
            f"FT: {ft_made / max(ft_n, 1) * 100:.1f}% ({ft_made}/{ft_n})"
        ),
        text_font_size="30pt",
        text_color=INK_MUTED,
        text_align="center",
        text_font_style="bold",
    )
)

# One label per zone of 2- and 3-pointers: name, FG%, made/attempts
for zone, shots in df[~is_ft].groupby(ZONE, sort=False):
    z_made = int((shots[RESULT] == MADE).sum())
    zx, zy = ZONE_ANCHORS.get(zone, (shots[X_FT].mean(), shots[Y_FT].mean()))
    p.add_layout(
        Label(
            x=zx,
            y=zy,
            text=f"{zone}: {z_made / len(shots) * 100:.0f}% ({z_made}/{len(shots)})",
            text_font_size="24pt",
            text_color=INK,
            text_align="center",
            text_baseline="top" if zy < BASELINE_Y else "middle",
            text_font_style="bold",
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
