"""anyplot.ai
spc-xbar-r: Statistical Process Control Chart (X-bar/R)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import sys


# Remove script directory from sys.path so 'bokeh.py' doesn't shadow the installed bokeh package
if sys.path and sys.path[0] not in ("", None):
    sys.path.pop(0)

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import column
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label, Legend, LegendItem, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — semantic roles for SPC signals
CLR_IN_CONTROL = "#009E73"  # position 1 — in-control (green = OK)
CLR_OOC = "#AE3030"  # position 5 — out-of-control (red = error)
CLR_WARNING = "#DDCC77"  # amber anchor — ±2σ warning limits

# Constants
A2, D3, D4 = 0.577, 0.0, 2.114  # standard SPC constants for subgroup size n=5

# Columns: set these to your table's column names
SAMPLE = "Sample Number"  # role: sample_id
MEAN = "X̄ (Sample Mean, mm)"  # role: sample_mean
RANGE = "R (Sample Range, mm)"  # role: sample_range
UCL = "UCL"  # role: ucl
LCL = "LCL"  # role: lcl
CENTER = "CL"  # role: center_line

# Data: CNC shaft diameter measurements (subgroups of 5); replace with your own table of
# per-sample means and ranges, for example df = pd.read_csv("samples.csv")
np.random.seed(42)
n_samples = 30
measurements = np.random.normal(25.0, 0.05, (n_samples, 5))
measurements[8] += 0.15  # process shift up at sample 9
measurements[17] -= 0.18  # process shift down at sample 18
measurements[24] += 0.20  # process shift up at sample 25
sample_ranges = measurements.max(axis=1) - measurements.min(axis=1)
sample_ranges[12] *= 3.5  # abnormal range spike at sample 13
df = pd.DataFrame({SAMPLE: np.arange(1, n_samples + 1), MEAN: measurements.mean(axis=1), RANGE: sample_ranges})

# Plot
x_bar_bar = df[MEAN].mean()
r_bar = df[RANGE].mean()

# X-bar chart limits (UCL/LCL at ±3σ, warning limits at ±2σ)
ucl_xbar = x_bar_bar + A2 * r_bar
lcl_xbar = x_bar_bar - A2 * r_bar
uwl_xbar = x_bar_bar + (2 / 3) * A2 * r_bar
lwl_xbar = x_bar_bar - (2 / 3) * A2 * r_bar

# R chart limits (LCL=0 for n≤6 since D3=0)
ucl_r = D4 * r_bar
lcl_r = D3 * r_bar
uwl_r = r_bar + (2 / 3) * (ucl_r - r_bar)
lwl_r = max(0.0, r_bar - (2 / 3) * (r_bar - lcl_r))

# Identify out-of-control points
ooc_xbar = ((df[MEAN] > ucl_xbar) | (df[MEAN] < lcl_xbar)).to_numpy()
ooc_r = ((df[RANGE] > ucl_r) | (df[RANGE] < lcl_r)).to_numpy()

# ColumnDataSources: all rows for the line, split by status for the markers
src_xbar_line = ColumnDataSource(df)
src_xbar_ok = ColumnDataSource(df[~ooc_xbar].assign(status="In Control"))
src_xbar_ooc = ColumnDataSource(df[ooc_xbar].assign(status="Out of Control"))
src_r_line = ColumnDataSource(df)
src_r_ok = ColumnDataSource(df[~ooc_r].assign(status="In Control"))
src_r_ooc = ColumnDataSource(df[ooc_r].assign(status="Out of Control"))

# === Canvas: 3200 × 1800 — two panels (895 each) + 10px spacing ===
W, H = 3200, 1800
CH = 895  # 895 + 10 spacing + 895 = 1800
last = df[SAMPLE].max()
x_range = Range1d(start=0.0, end=last + 5.8)
label_x = last + 0.8

# Label style for control-limit annotations
lbl = {"text_font_size": "34pt", "text_alpha": 0.9, "text_font_style": "bold"}

# === X-bar chart (top panel) ===
p_xbar = figure(
    width=W,
    height=CH,
    title="spc-xbar-r · python · bokeh · anyplot.ai",
    x_range=x_range,
    y_axis_label=MEAN,
    toolbar_location=None,
    min_border_top=110,
    min_border_left=180,
    min_border_right=150,
    min_border_bottom=10,
)
# Zone fills: Zone C (inner ±2σ) in green, Zone B (±2σ–±3σ) in amber
p_xbar.add_layout(BoxAnnotation(bottom=lwl_xbar, top=uwl_xbar, fill_color=CLR_IN_CONTROL, fill_alpha=0.07))
p_xbar.add_layout(BoxAnnotation(bottom=uwl_xbar, top=ucl_xbar, fill_color=CLR_WARNING, fill_alpha=0.08))
p_xbar.add_layout(BoxAnnotation(bottom=lcl_xbar, top=lwl_xbar, fill_color=CLR_WARNING, fill_alpha=0.08))

# Data line and markers
p_xbar.line(SAMPLE, MEAN, source=src_xbar_line, line_width=3.0, line_color=CLR_IN_CONTROL, line_alpha=0.75)
glyph_xbar_ok = p_xbar.scatter(SAMPLE, MEAN, source=src_xbar_ok, size=16, color=CLR_IN_CONTROL, alpha=0.9)
glyph_xbar_ooc = p_xbar.scatter(
    SAMPLE, MEAN, source=src_xbar_ooc, size=24, color=CLR_OOC, marker="diamond", line_color=INK, line_width=1.5
)

# Hover only on the marker layers, which carry the status column
p_xbar.add_tools(
    HoverTool(
        renderers=[glyph_xbar_ok, glyph_xbar_ooc],
        tooltips=[
            ("Sample", f"@{{{SAMPLE}}}"),
            ("X̄", f"@{{{MEAN}}}{{0.000}} mm"),
            ("Status", "@status"),
            (UCL, f"{ucl_xbar:.3f}"),
            (f"{CENTER} (X̄̄)", f"{x_bar_bar:.3f}"),
            (LCL, f"{lcl_xbar:.3f}"),
        ],
    )
)

# Control limit lines
p_xbar.add_layout(Span(location=ucl_xbar, dimension="width", line_color=CLR_OOC, line_dash="dashed", line_width=3.0))
p_xbar.add_layout(Span(location=lcl_xbar, dimension="width", line_color=CLR_OOC, line_dash="dashed", line_width=3.0))
p_xbar.add_layout(Span(location=x_bar_bar, dimension="width", line_color=INK, line_width=3.0))
p_xbar.add_layout(
    Span(location=uwl_xbar, dimension="width", line_color=CLR_WARNING, line_dash="dotted", line_width=2.0)
)
p_xbar.add_layout(
    Span(location=lwl_xbar, dimension="width", line_color=CLR_WARNING, line_dash="dotted", line_width=2.0)
)

# Limit annotations (right side, in data coordinates)
p_xbar.add_layout(Label(x=label_x, y=ucl_xbar, text=f"UCL={ucl_xbar:.3f}", text_color=CLR_OOC, **lbl))
p_xbar.add_layout(Label(x=label_x, y=lcl_xbar, text=f"LCL={lcl_xbar:.3f}", text_color=CLR_OOC, **lbl))
p_xbar.add_layout(Label(x=label_x, y=x_bar_bar, text=f"X̄̄={x_bar_bar:.3f}", text_color=INK, **lbl))
amber_lbl = {**lbl, "background_fill_color": ELEVATED_BG, "background_fill_alpha": 0.85}
p_xbar.add_layout(Label(x=label_x, y=uwl_xbar, text="+2σ", text_color=INK_SOFT, **amber_lbl))
p_xbar.add_layout(Label(x=label_x, y=lwl_xbar, text="−2σ", text_color=INK_SOFT, **amber_lbl))

# Legend
legend_xbar = Legend(
    items=[
        LegendItem(label="In Control", renderers=[glyph_xbar_ok]),
        LegendItem(label="Out of Control", renderers=[glyph_xbar_ooc]),
    ],
    location="top_left",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    border_line_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    padding=16,
    spacing=10,
)
legend_xbar.click_policy = "hide"
p_xbar.add_layout(legend_xbar)

# X-bar styling
p_xbar.title.text_font_size = "50pt"
p_xbar.title.text_color = INK
p_xbar.title.text_font_style = "bold"
p_xbar.yaxis.axis_label_text_font_size = "42pt"
p_xbar.yaxis.major_label_text_font_size = "34pt"
p_xbar.yaxis.axis_label_text_color = INK
p_xbar.yaxis.major_label_text_color = INK_SOFT
p_xbar.yaxis.axis_line_color = INK_SOFT
p_xbar.yaxis.major_tick_line_color = INK_SOFT
p_xbar.yaxis.minor_tick_line_color = None
p_xbar.xaxis.visible = False
p_xbar.ygrid.grid_line_color = INK
p_xbar.ygrid.grid_line_alpha = 0.12
p_xbar.xgrid.grid_line_alpha = 0.0
p_xbar.outline_line_color = None
p_xbar.background_fill_color = PAGE_BG
p_xbar.border_fill_color = PAGE_BG

# === R chart (bottom panel) ===
p_r = figure(
    width=W,
    height=CH,
    x_range=p_xbar.x_range,
    y_range=Range1d(start=lcl_r, end=max(df[RANGE].max(), ucl_r) * 1.08),
    x_axis_label=SAMPLE,
    y_axis_label=RANGE,
    toolbar_location=None,
    min_border_top=10,
    min_border_left=180,
    min_border_right=150,
    min_border_bottom=160,
)
# Zone fills for R chart (asymmetric — LCL=0 for n≤6)
p_r.add_layout(BoxAnnotation(bottom=lwl_r, top=uwl_r, fill_color=CLR_IN_CONTROL, fill_alpha=0.07))
p_r.add_layout(BoxAnnotation(bottom=uwl_r, top=ucl_r, fill_color=CLR_WARNING, fill_alpha=0.08))

# Series
p_r.line(SAMPLE, RANGE, source=src_r_line, line_width=3.0, line_color=CLR_IN_CONTROL, line_alpha=0.75)
glyph_r_ok = p_r.scatter(SAMPLE, RANGE, source=src_r_ok, size=16, color=CLR_IN_CONTROL, alpha=0.9)
glyph_r_ooc = p_r.scatter(
    SAMPLE, RANGE, source=src_r_ooc, size=24, color=CLR_OOC, marker="diamond", line_color=INK, line_width=1.5
)

p_r.add_tools(
    HoverTool(
        renderers=[glyph_r_ok, glyph_r_ooc],
        tooltips=[
            ("Sample", f"@{{{SAMPLE}}}"),
            ("Range", f"@{{{RANGE}}}{{0.000}} mm"),
            ("Status", "@status"),
            (UCL, f"{ucl_r:.3f}"),
            (f"{CENTER} (R̄)", f"{r_bar:.3f}"),
        ],
    )
)

# Control limits for R chart (the LCL sits on the axis floor)
p_r.add_layout(Span(location=lcl_r, dimension="width", line_color=CLR_OOC, line_dash="dashed", line_width=3.0))
p_r.add_layout(Span(location=ucl_r, dimension="width", line_color=CLR_OOC, line_dash="dashed", line_width=3.0))
p_r.add_layout(Span(location=r_bar, dimension="width", line_color=INK, line_width=3.0))
p_r.add_layout(Span(location=uwl_r, dimension="width", line_color=CLR_WARNING, line_dash="dotted", line_width=2.0))
if lwl_r > 0:
    p_r.add_layout(Span(location=lwl_r, dimension="width", line_color=CLR_WARNING, line_dash="dotted", line_width=2.0))

# Limit annotations for R chart
p_r.add_layout(Label(x=label_x, y=lcl_r, text=f"LCL={lcl_r:.3f}", text_color=CLR_OOC, **lbl))
p_r.add_layout(Label(x=label_x, y=ucl_r, text=f"UCL={ucl_r:.3f}", text_color=CLR_OOC, **lbl))
p_r.add_layout(Label(x=label_x, y=r_bar, text=f"R̄={r_bar:.3f}", text_color=INK, **lbl))
p_r.add_layout(Label(x=label_x, y=uwl_r, text="+2σ", text_color=INK_SOFT, **amber_lbl))
if lwl_r > 0:
    p_r.add_layout(Label(x=label_x, y=lwl_r, text="−2σ", text_color=INK_SOFT, **amber_lbl))

# Legend for R chart
legend_r = Legend(
    items=[
        LegendItem(label="In Control", renderers=[glyph_r_ok]),
        LegendItem(label="Out of Control", renderers=[glyph_r_ooc]),
    ],
    location="top_left",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    border_line_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    padding=16,
    spacing=10,
)
legend_r.click_policy = "hide"
p_r.add_layout(legend_r)

# R chart styling
p_r.xaxis.axis_label_text_font_size = "42pt"
p_r.yaxis.axis_label_text_font_size = "42pt"
p_r.xaxis.major_label_text_font_size = "34pt"
p_r.yaxis.major_label_text_font_size = "34pt"
p_r.xaxis.axis_label_text_color = INK
p_r.yaxis.axis_label_text_color = INK
p_r.xaxis.major_label_text_color = INK_SOFT
p_r.yaxis.major_label_text_color = INK_SOFT
p_r.xaxis.axis_line_color = INK_SOFT
p_r.yaxis.axis_line_color = INK_SOFT
p_r.xaxis.major_tick_line_color = INK_SOFT
p_r.yaxis.major_tick_line_color = INK_SOFT
p_r.xaxis.minor_tick_line_color = None
p_r.yaxis.minor_tick_line_color = None
p_r.ygrid.grid_line_color = INK
p_r.ygrid.grid_line_alpha = 0.12
p_r.xgrid.grid_line_alpha = 0.0
p_r.outline_line_color = None
p_r.background_fill_color = PAGE_BG
p_r.border_fill_color = PAGE_BG

# === Layout and Export ===
layout = column(p_xbar, p_r, spacing=10)

# Write interactive HTML; strip default browser body margins for correct viewport fill
output_file(f"plot-{THEME}.html")
save(layout)
html_path = Path(f"plot-{THEME}.html")
html_content = html_path.read_text()
html_content = html_content.replace("<body>", f'<body style="margin:0;padding:0;background:{PAGE_BG};">', 1)
html_path.write_text(html_content)

# Screenshot via headless Chrome (Selenium — export_png not available on this system)
# Use CDP setDeviceMetricsOverride to guarantee an exact W×H viewport (DPR=1),
# bypassing the window-chrome overhead that --window-size alone leaves.
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{html_path.resolve()}")
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
