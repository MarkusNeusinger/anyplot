"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
import sys
import time
from pathlib import Path


_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import HoverTool, Legend, LegendItem, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (position 1 is always the first categorical series)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DIMENSIONS = ["Height (cm)", "Arm span (cm)", "Weight (kg)", "Vertical jump (cm)"]  # role: dimension_
HEIGHT, ARM_SPAN, WEIGHT, JUMP = DIMENSIONS
SPORT = "Sport"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("athletes.csv")
# 90 invented athletes, 30 per sport: arm span and weight rise with height, the jump falls with weight
rng = np.random.default_rng(42)
n_per_sport = 30
# (mean height, height sd, mean weight, mean jump) per sport
profiles = {"Gymnasts": (164, 6, 58, 58), "Swimmers": (180, 7, 76, 52), "Rowers": (188, 6, 88, 47)}
frames = []
for sport, (h_mean, h_sd, w_mean, j_mean) in profiles.items():
    height = rng.normal(h_mean, h_sd, n_per_sport)
    arm_span = 1.02 * height + rng.normal(0, 2.5, n_per_sport)
    weight = w_mean + 0.8 * (height - h_mean) + rng.normal(0, 4, n_per_sport)
    jump = j_mean - 0.6 * (weight - w_mean) + rng.normal(0, 3, n_per_sport)
    frames.append(pd.DataFrame({HEIGHT: height, ARM_SPAN: arm_span, WEIGHT: weight, JUMP: jump, SPORT: sport}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
# Normalize each dimension to [0, 1] so no axis is squeezed by larger units
lo, hi = df[DIMENSIONS].min(), df[DIMENSIONS].max()
df_norm = (df[DIMENSIONS] - lo) / (hi - lo)

# Colors by sport (Imprint palette, canonical order)
sport_list = list(df[SPORT].unique())
colors = {name: IMPRINT_PALETTE[i] for i, name in enumerate(sport_list)}

# Create figure (3200x1800 px landscape canvas)
title = "parallel-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label="Dimension",
    y_axis_label="Normalized Value",
    x_range=(-0.3, len(DIMENSIONS) - 0.5),
    y_range=(-0.05, 1.10),
    toolbar_location=None,  # bokeh's default toolbar adds ~30-50px above the plot
    min_border_bottom=160,  # room for 34pt x-tick labels + 42pt x-axis label
    min_border_left=180,  # room for 34pt y-tick labels + 42pt y-axis label
    min_border_top=110,  # room for 50pt title
    min_border_right=50,
)

# Plot parallel coordinates - one polyline per observation, colored by sport.
# line_alpha=0.4 eases the densest crossover region (Weight to Vertical jump)
# while preserving the crossing pattern. Each sport gets its own multi_line plus an empty opaque,
# thicker line that only serves as the legend key, so the key stays readable on
# both pages. muted_alpha lets a legend click isolate a single sport.
x_coords = list(range(len(DIMENSIONS)))
renderers = []
legend_items = []
for name, color in colors.items():
    rows = df_norm[df[SPORT] == name]
    lines = p.multi_line(
        xs=[x_coords] * len(rows),
        ys=rows.values.tolist(),
        line_color=color,
        line_alpha=0.4,
        line_width=2.5,
        muted_alpha=0.05,
        name=name,
    )
    key = p.line(x=[np.nan], y=[np.nan], line_color=color, line_width=6)
    renderers.append(lines)
    legend_items.append(LegendItem(label=name, renderers=[key, lines]))
p.add_layout(Legend(items=legend_items))

# Hover shows which sport a given line belongs to - bokeh's signature interactive feature
hover = HoverTool(renderers=renderers, tooltips=[(SPORT, "$name")], line_policy="nearest")
p.add_tools(hover)

# Vertical axis line per dimension - bolder than the shared 0.15-alpha grid so
# each of the four parallel-coordinate axes reads as a distinct anchor line.
for x in x_coords:
    p.add_layout(Span(location=x, dimension="height", line_color=INK_SOFT, line_width=2, line_alpha=0.6))

p.legend.click_policy = "mute"
p.legend.title = SPORT
p.legend.location = "top_right"
p.legend.label_text_font_size = "30pt"
p.legend.title_text_font_size = "32pt"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = None
p.legend.glyph_height = 40
p.legend.glyph_width = 60
p.legend.label_standoff = 16
p.legend.padding = 28
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Custom x-axis labels with original scale ranges
axis_labels = []
for dim in DIMENSIONS:
    name, _, unit = dim.partition(" (")
    axis_labels.append(f"{name}\n({lo[dim]:.0f}-{hi[dim]:.0f}{' ' + unit.rstrip(')') if unit else ''})")
p.xaxis.ticker = x_coords
p.xaxis.major_label_overrides = dict(enumerate(axis_labels))

# Text sizes and typography for 3200x1800 px canvas - helvetica throughout for
# a deliberate, publication-grade look rather than bokeh's default font stack
p.title.text_font = "helvetica"
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font = "helvetica"
p.yaxis.axis_label_text_font = "helvetica"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font = "helvetica"
p.yaxis.major_label_text_font = "helvetica"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.legend.label_text_font = "helvetica"
p.legend.title_text_font = "helvetica"

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

# Grid styling - subtle; the per-dimension Span lines already mark the x positions
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Save outputs - write HTML then screenshot with headless Chrome (bokeh's export_png
# is unreliable in this environment; see prompts/library/bokeh.md)
output_file(f"plot-{THEME}.html", title=title)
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
# Headless Chrome's --window-size sets the OUTER window (a phantom ~143px
# title bar eats into it even headless), so innerHeight ends up short of H.
# Override the viewport directly via CDP for an exact WxH capture.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
