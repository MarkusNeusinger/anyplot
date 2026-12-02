""" anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per cohort in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RETENTION_TARGET = 20  # key retention benchmark (percent) drawn as the dashed reference line

# Columns: set these to your table's column names
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retention Rate (%)"  # role: retention_rate
COHORT = "Cohort"  # role: cohort
COHORT_SIZE = "Cohort Size"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
weeks = np.arange(0, 13)
cohort_specs = {
    "Jan 2025": {"size": 1245, "decay": 0.22},
    "Feb 2025": {"size": 1380, "decay": 0.17},
    "Mar 2025": {"size": 1520, "decay": 0.13},
    "Apr 2025": {"size": 1410, "decay": 0.09},
    "May 2025": {"size": 1680, "decay": 0.06},
}
frames = []
for cohort_name, spec in cohort_specs.items():
    base = 100 * np.exp(-spec["decay"] * weeks)
    retention = np.clip(base + np.random.normal(0, 1.2, len(weeks)), 0, 100)
    retention[0] = 100.0
    frames.append(pd.DataFrame({WEEK: weeks, RETENTION: retention, COHORT: cohort_name, COHORT_SIZE: spec["size"]}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
title = "line-retention-cohort · python · bokeh · anyplot.ai"

# 3200×1800 landscape canvas, toolbar hidden for static PNG
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=WEEK,
    y_axis_label=RETENTION,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=130,
    min_border_right=60,
)

# Progressive visual weight: older cohorts are thinner and more transparent
cohort_rows = list(df.groupby(COHORT, sort=False))
legend_items = []
for i, (cohort, rows) in enumerate(cohort_rows):
    recency = i / max(len(cohort_rows) - 1, 1)  # 0 = oldest cohort, 1 = newest
    alpha = 0.7 + 0.3 * recency
    source = ColumnDataSource(rows)
    label = f"{cohort} (n={rows[COHORT_SIZE].max():,.0f})"
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]  # colors repeat beyond eight cohorts

    line = p.line(
        x=WEEK,
        y=RETENTION,
        source=source,
        line_width=3.0 + 2.5 * recency,
        line_color=color,
        line_alpha=alpha,
        line_dash="dashed" if recency < 0.5 else "solid",
    )
    scatter = p.scatter(
        x=WEEK,
        y=RETENTION,
        source=source,
        size=9 + i * 2,
        fill_color=color,
        fill_alpha=alpha,
        line_color=PAGE_BG,
        line_width=2,
    )
    legend_items.append((label, [line, scatter]))

# HoverTool for interactive HTML
hover = HoverTool(
    tooltips=[
        (COHORT, f"@{{{COHORT}}}"),
        (WEEK, f"@{{{WEEK}}}"),
        (RETENTION, f"@{{{RETENTION}}}{{0.0}}%"),
        (COHORT_SIZE, f"@{{{COHORT_SIZE}}}{{,}}"),
    ],
    mode="mouse",
)
p.add_tools(hover)

# Reference line at the retention target, underneath the curves
threshold = Span(
    location=RETENTION_TARGET,
    dimension="width",
    line_color=INK_MUTED,
    line_dash="dashed",
    line_width=2.5,
    line_alpha=0.75,
    level="underlay",
)
p.add_layout(threshold)

threshold_label = Label(
    x=df[WEEK].min() + 0.2,
    y=RETENTION_TARGET,
    text=f"{RETENTION_TARGET}% threshold",
    text_font_size="26pt",
    text_color=INK_MUTED,
    y_offset=10,
    text_align="left",
)
p.add_layout(threshold_label)

# Legend — larger text for canvas readability
legend = Legend(items=legend_items, location="top_right")
legend.label_text_font_size = "34pt"
legend.label_text_color = INK_SOFT
legend.glyph_height = 48
legend.glyph_width = 48
legend.spacing = 14
legend.padding = 24
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 0.92
legend.border_line_color = INK_SOFT
legend.border_line_alpha = 0.3
p.add_layout(legend)

# Axis ranges
p.y_range.start = 0
p.y_range.end = 100 * 1.05
p.x_range.start = df[WEEK].min() - 0.3
p.x_range.end = df[WEEK].max() + 0.3

# Theme-adaptive chrome
p.title.text_font_size = "50pt"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_alpha = 0
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # remove box frame — L-shape via axes only

p.axis.axis_line_width = 2

# Save HTML (no toolbar) for screenshot
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome — use oversized viewport then crop to exact canvas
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
# Headless --window-size sets the outer window; pin the viewport exactly via CDP
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme's page color so no light line shows at the canvas edge
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()

# Re-save HTML with toolbar for the interactive catalog artifact
p.toolbar_location = "above"
output_file(f"plot-{THEME}.html")
save(p)
