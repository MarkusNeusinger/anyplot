""" anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-02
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
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Pitch styling (theme-adaptive)
PITCH_FILL = "#3d8b45" if THEME == "light" else "#2a6030"
PITCH_LINE = "#2E7D32" if THEME == "light" else "#4CAF50"
GOAL_COLOR = "#888888" if THEME == "light" else "#AAAAAA"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PITCH_L, PITCH_W = 105.0, 68.0  # FIFA pitch in meters
SUCCESS = "successful"  # outcome label that counts as a completed event
SHOT = "shot"  # the event type the danger-zone callout counts, drawn last
# Semantic event styling (Imprint palette: passes brand green, shots matte red = danger/goal);
# unknown event types fall back to palette position and marker cycle.
EVENT_COLOR = {
    "pass": IMPRINT_PALETTE[0],
    "shot": IMPRINT_PALETTE[4],
    "tackle": IMPRINT_PALETTE[2],
    "interception": IMPRINT_PALETTE[3],
}
EVENT_MARKER = {"pass": "circle", "shot": "star", "tackle": "triangle", "interception": "diamond"}
MARKER_CYCLE = ["circle", "star", "triangle", "diamond", "square", "inverted_triangle", "hex", "plus"]
MARKER_SIZE = {"star": 28, "diamond": 22, "triangle": 20}  # circle and others: 18
# Arrow style: line width and head size in px on the 3200 px canvas, opacity for successful and missed events
ARROW_WIDTH, ARROW_HEAD = 4, 22
ARROW_ALPHA_OK, ARROW_ALPHA_MISS = 0.7, 0.45
POST_HALF = 3.66  # half the 7.32 m goal width
MISS_CLEARANCE = 2.0  # missed shots end at least this far outside a post

# Columns: set these to your table's column names
X = "Pitch length (m)"  # role: x
Y = "Pitch width (m)"  # role: y
EVENT = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome
END_X = "End length (m)"  # role: end_x
END_Y = "End width (m)"  # role: end_y

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
np.random.seed(42)
n_events = 120
event_types = np.random.choice(["pass", "shot", "tackle", "interception"], size=n_events, p=[0.45, 0.15, 0.22, 0.18])
x_start = np.zeros(n_events)
y_start = np.zeros(n_events)
x_end = np.full(n_events, np.nan)
y_end = np.full(n_events, np.nan)
outcomes = []
for i, etype in enumerate(event_types):
    if etype == "pass":
        x_start[i] = np.random.uniform(10, 90)
        y_start[i] = np.random.uniform(5, 63)
        angle = np.random.uniform(-np.pi / 2, np.pi / 2)
        dist = np.random.uniform(5, 40)
        x_end[i] = np.clip(x_start[i] + dist * np.cos(angle), 0, 105)
        y_end[i] = np.clip(y_start[i] + dist * np.sin(angle), 0, 68)
        outcomes.append(np.random.choice(["successful", "unsuccessful"], p=[0.78, 0.22]))
    elif etype == "shot":
        x_start[i] = np.random.uniform(70, 100)
        y_start[i] = np.random.uniform(15, 53)
        x_end[i] = 105
        aim = np.random.uniform(28, 40)
        outcomes.append(np.random.choice(["successful", "unsuccessful"], p=[0.30, 0.70]))
        if outcomes[-1] == "successful":  # between the posts
            y_end[i] = 34 + (aim - 34) * (POST_HALF - 0.5) / 6
        else:  # wide of a post, beyond the miss clearance
            y_end[i] = (
                34 - POST_HALF - MISS_CLEARANCE - (34 - aim)
                if aim < 34
                else 34 + POST_HALF + MISS_CLEARANCE + (aim - 34)
            )
    elif etype == "tackle":
        x_start[i] = np.random.uniform(15, 75)
        y_start[i] = np.random.uniform(5, 63)
        outcomes.append(np.random.choice(["successful", "unsuccessful"], p=[0.65, 0.35]))
    else:
        x_start[i] = np.random.uniform(20, 80)
        y_start[i] = np.random.uniform(5, 63)
        outcomes.append(np.random.choice(["successful", "unsuccessful"], p=[0.72, 0.28]))
df = pd.DataFrame({X: x_start, Y: y_start, EVENT: event_types, OUTCOME: outcomes, END_X: x_end, END_Y: y_end})

# Plot: reads only df and the constants above
# 3200x1800 landscape, toolbar disabled to avoid height drift. The frame is sized in pixels so one
# meter spans the same pixels on both axes (match_aspect=True would resize the canvas); the legend
# sits in the right margin, so the pitch fills the height of the canvas.
W, H = 3200, 1800
BORDER_L, BORDER_R, BORDER_T, BORDER_B = 180, 50, 110, 170
PAD_X, PAD_Y = 8.0, 3.5  # meters of margin around the pitch
y_lo, y_hi = -PAD_Y, PITCH_W + PAD_Y + 2.5  # extra room on top for the shot callout
frame_h = H - BORDER_T - BORDER_B
px_per_m = frame_h / (y_hi - y_lo)
frame_w = round(px_per_m * (PITCH_L + 2 * PAD_X))
p = figure(
    width=W,
    height=H,
    frame_width=frame_w,
    frame_height=frame_h,
    title="scatter-pitch-events · python · bokeh · anyplot.ai",
    x_axis_label=X,
    y_axis_label=Y,
    x_range=Range1d(-PAD_X, PITCH_L + PAD_X),
    y_range=Range1d(y_lo, y_hi),
    toolbar_location=None,
    min_border_bottom=BORDER_B,
    min_border_left=BORDER_L,
    min_border_top=BORDER_T,
    min_border_right=BORDER_R,
)
cx_mid, cy_mid = PITCH_L / 2, PITCH_W / 2

# Pitch background and mow-pattern stripes
p.rect(x=cx_mid, y=cy_mid, width=PITCH_L, height=PITCH_W, fill_color=PITCH_FILL, fill_alpha=0.12, line_color=None)
for k, stripe_x in enumerate(np.arange(0, PITCH_L, 10)):
    stripe_alpha = 0.08 if k % 2 == 0 else 0.0
    p.rect(
        x=stripe_x + min(10, PITCH_L - stripe_x) / 2,
        y=cy_mid,
        width=min(10, PITCH_L - stripe_x),
        height=PITCH_W,
        fill_color=PITCH_LINE,
        fill_alpha=stripe_alpha,
        line_color=None,
    )

# Danger zone (attacking third)
p.rect(
    x=PITCH_L - 9, y=cy_mid, width=18, height=PITCH_W, fill_color=EVENT_COLOR[SHOT], fill_alpha=0.08, line_color=None
)
p.rect(
    x=PITCH_L - 5, y=cy_mid, width=10, height=PITCH_W, fill_color=EVENT_COLOR[SHOT], fill_alpha=0.05, line_color=None
)

# Outline, halfway line, center circle and spot
p.line([0, PITCH_L, PITCH_L, 0, 0], [0, 0, PITCH_W, PITCH_W, 0], line_color=PITCH_LINE, line_width=4)
p.line([cx_mid, cx_mid], [0, PITCH_W], line_color=PITCH_LINE, line_width=3)
theta = np.linspace(0, 2 * np.pi, 100)
p.line(cx_mid + 9.15 * np.cos(theta), cy_mid + 9.15 * np.sin(theta), line_color=PITCH_LINE, line_width=3)
p.scatter([cx_mid], [cy_mid], size=10, color=PITCH_LINE)

# Penalty areas, goal areas, penalty spots and arcs: left end, then mirrored to the right end
arc_theta = np.linspace(-0.93, 0.93, 50)
for side, x0 in ((1, 0.0), (-1, PITCH_L)):
    p.line(
        [x0, x0 + side * 16.5, x0 + side * 16.5, x0],
        [cy_mid - 20.15, cy_mid - 20.15, cy_mid + 20.15, cy_mid + 20.15],
        line_color=PITCH_LINE,
        line_width=3,
    )
    p.line(
        [x0, x0 + side * 5.5, x0 + side * 5.5, x0],
        [cy_mid - 9.15, cy_mid - 9.15, cy_mid + 9.15, cy_mid + 9.15],
        line_color=PITCH_LINE,
        line_width=3,
    )
    p.scatter([x0 + side * 11], [cy_mid], size=8, color=PITCH_LINE)
    p.line(
        x0 + side * (11 + 9.15 * np.cos(arc_theta)),
        cy_mid + 9.15 * np.sin(arc_theta),
        line_color=PITCH_LINE,
        line_width=3,
    )
    # Goal posts: 7.32 m wide, 1.5 m deep behind the goal line
    p.line([x0, x0 - side * 1.5], [cy_mid - 3.66, cy_mid - 3.66], line_color=GOAL_COLOR, line_width=6)
    p.line([x0, x0 - side * 1.5], [cy_mid + 3.66, cy_mid + 3.66], line_color=GOAL_COLOR, line_width=6)
    p.line([x0 - side * 1.5] * 2, [cy_mid - 3.66, cy_mid + 3.66], line_color=GOAL_COLOR, line_width=6)

# Corner arcs, each curving into the pitch
for cx, cy, a0 in [(0, 0, 0), (PITCH_L, 0, np.pi / 2), (PITCH_L, PITCH_W, np.pi), (0, PITCH_W, 3 * np.pi / 2)]:
    ca = np.linspace(a0, a0 + np.pi / 2, 25)
    p.line(cx + np.cos(ca), cy + np.sin(ca), line_color=PITCH_LINE, line_width=3)

# Event markers plus directional arrows: one group per event type and outcome, the shot type last for emphasis.
# An arrow is a segment glyph plus a rotated triangle head sharing its marker's legend label, so one legend
# click hides marker and arrows together.
events = sorted(df[EVENT].unique(), key=lambda e: e == SHOT)
head_len = ARROW_HEAD * 0.75 / px_per_m  # triangle height in meters
marker_renderers = []
for i, event in enumerate(events):
    color = EVENT_COLOR.get(event, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)])
    marker = EVENT_MARKER.get(event, MARKER_CYCLE[i % len(MARKER_CYCLE)])
    is_shot = event == SHOT
    for ok in (True, False):
        subset = df[(df[EVENT] == event) & ((df[OUTCOME] == SUCCESS) == ok)]
        if subset.empty:
            continue
        alpha = ARROW_ALPHA_OK if ok else ARROW_ALPHA_MISS
        moves = subset[subset[END_X].notna() & subset[END_Y].notna()]
        dx, dy = moves[END_X] - moves[X], moves[END_Y] - moves[Y]
        length = np.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        shaft = ColumnDataSource(
            {
                "x0": moves[X],
                "y0": moves[Y],
                "x1": moves[END_X] - ux * head_len * 0.9,
                "y1": moves[END_Y] - uy * head_len * 0.9,
            }
        )
        heads = ColumnDataSource(
            {
                "x": moves[END_X] - ux * head_len / 2,
                "y": moves[END_Y] - uy * head_len / 2,
                "angle": np.arctan2(dy, dx) - np.pi / 2,
            }
        )
        label = f"{str(event).capitalize()} ({'success' if ok else 'miss'})"
        p.segment(
            "x0",
            "y0",
            "x1",
            "y1",
            source=shaft,
            line_color=color,
            line_alpha=alpha,
            line_width=ARROW_WIDTH,
            legend_label=label,
        )
        p.scatter(
            "x",
            "y",
            source=heads,
            marker="triangle",
            angle="angle",
            size=ARROW_HEAD,
            fill_color=color,
            fill_alpha=alpha,
            line_color=color,
            line_alpha=alpha,
            legend_label=label,
        )
        marker_r = p.scatter(
            x=X,
            y=Y,
            source=ColumnDataSource(subset),
            marker=marker,
            size=MARKER_SIZE.get(marker, 18),
            fill_color=color,
            fill_alpha=0.90 if ok else 0.28,
            line_color=INK if is_shot else color,
            line_width=2 if is_shot else 2.5,
            line_alpha=0.95,
            legend_label=label,
        )
        marker_renderers.append(marker_r)

p.add_tools(
    HoverTool(
        renderers=marker_renderers,
        tooltips=[("Event", f"@{{{EVENT}}} (@{{{OUTCOME}}})"), ("Position (m)", f"@{{{X}}}{{0.0}}, @{{{Y}}}{{0.0}}")],
    )
)

# Storytelling annotation: shot summary in the danger zone
shots = df[df[EVENT] == SHOT]
p.add_layout(
    Label(
        x=PITCH_L,
        y=PITCH_W + 1,
        text_align="right",
        text=f"{len(shots)} shots · {int((shots[OUTCOME] == SUCCESS).sum())} on target",
        text_font_size="26pt",
        text_color=EVENT_COLOR[SHOT],
        text_font_style="bold",
        text_alpha=0.9,
    )
)

# Legend: one column in the right margin, keys at the size of the markers
p.add_layout(p.legend[0], "right")
p.legend.orientation = "vertical"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.glyph_width = 60
p.legend.glyph_height = 60
p.legend.label_standoff = 16
p.legend.spacing = 14
p.legend.padding = 20
p.legend.margin = 0
p.legend.background_fill_alpha = 0.92
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.border_line_width = 1
p.legend.click_policy = "hide"

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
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
p.grid.grid_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save interactive HTML
output_file(f"plot-{THEME}.html", title="scatter-pitch-events · python · bokeh · anyplot.ai")
save(p)

# Save PNG via Selenium; CDP override forces exact W×H viewport regardless of browser chrome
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
