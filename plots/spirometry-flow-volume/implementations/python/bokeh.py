"""anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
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
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # measured loop (the patient)
PREDICTED = IMPRINT_PALETTE[2]  # predicted normal reference loop
ACCENT_PEF = IMPRINT_PALETTE[4]  # matte-red focal anchor for Peak Expiratory Flow
ACCENT_FEV1 = IMPRINT_PALETTE[3]  # ochre focal for FEV1 landmark

# Constants
FLOW_LABEL = "Flow (L/s)"  # y-axis title the spec mandates for both limbs

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
n_points = 160

# Clinical landmarks for an adult with a mildly reduced loop
fvc_measured = 4.2  # forced vital capacity (L)
pef_measured = 9.5  # peak expiratory flow (L/s)
fvc_predicted = 4.8
pef_predicted = 10.8

# Expiratory limb (measured): sharp rise to PEF then concave decline
volume_exp = np.linspace(0, fvc_measured, n_points)
t_exp = volume_exp / fvc_measured
pef_fraction = 0.12  # PEF occurs early in the forced exhalation
rise = pef_measured * np.sin(np.pi / 2 * t_exp / pef_fraction)
decline = pef_measured * (1 - (t_exp - pef_fraction) / (1 - pef_fraction))
flow_exp = np.where(t_exp <= pef_fraction, rise, decline)
flow_exp = np.maximum(flow_exp, 0.0)
flow_exp[t_exp > pef_fraction] *= 1 - 0.15 * ((t_exp[t_exp > pef_fraction] - pef_fraction) / (1 - pef_fraction)) ** 2

# Inspiratory limb (measured): symmetric U-shape below zero, on the same volume grid
flow_insp = -6.5 * np.sin(np.pi * volume_exp / fvc_measured)

# Predicted normal: expiratory limb
volume_pred = np.linspace(0, fvc_predicted, n_points)
t_pred = volume_pred / fvc_predicted
pef_frac_pred = 0.10
rise_pred = pef_predicted * np.sin(np.pi / 2 * t_pred / pef_frac_pred)
decline_pred = pef_predicted * (1 - (t_pred - pef_frac_pred) / (1 - pef_frac_pred))
flow_pred_exp = np.where(t_pred <= pef_frac_pred, rise_pred, decline_pred)
flow_pred_exp = np.maximum(flow_pred_exp, 0.0)
flow_pred_exp[t_pred > pef_frac_pred] *= (
    1 - 0.12 * ((t_pred[t_pred > pef_frac_pred] - pef_frac_pred) / (1 - pef_frac_pred)) ** 2
)

# Predicted normal: inspiratory limb
flow_pred_insp = -7.5 * np.sin(np.pi * volume_pred / fvc_predicted)

df = pd.DataFrame(
    {
        VOLUME: volume_exp,
        FLOW_EXP: flow_exp,
        FLOW_INSP: flow_insp,
        VOLUME_PRED: volume_pred,
        FLOW_PRED_EXP: flow_pred_exp,
        FLOW_PRED_INSP: flow_pred_insp,
    }
)

# Plot: reads only df and the constants above
fvc = df[VOLUME].max()
fvc_pred = df[VOLUME_PRED].max()
pef = df[FLOW_EXP].max()

# Close each loop into one connected path: expiration out, inspiration back
loop_measured = {
    VOLUME: np.concatenate([df[VOLUME], df[VOLUME][::-1]]),
    FLOW_LABEL: np.concatenate([df[FLOW_EXP], df[FLOW_INSP][::-1]]),
}
loop_predicted = {
    VOLUME: np.concatenate([df[VOLUME_PRED], df[VOLUME_PRED][::-1]]),
    FLOW_LABEL: np.concatenate([df[FLOW_PRED_EXP], df[FLOW_PRED_INSP][::-1]]),
}
source_measured = ColumnDataSource(loop_measured)
source_predicted = ColumnDataSource(loop_predicted)

# Landmark points on the measured curve
pef_idx = int(np.nanargmax(df[FLOW_EXP]))
pef_volume = df[VOLUME].iloc[pef_idx]
pef_flow = df[FLOW_EXP].iloc[pef_idx]

# FEV1 = volume exhaled after one second: each volume step takes dV / mean flow seconds
step_flow = (df[FLOW_EXP].to_numpy()[1:] + df[FLOW_EXP].to_numpy()[:-1]) / 2
step_volume = np.diff(df[VOLUME].to_numpy())
valid = np.isfinite(step_flow) & np.isfinite(step_volume) & (step_flow > 0)
elapsed = np.concatenate([[0.0], np.cumsum(step_volume[valid] / step_flow[valid])])
volume_at_step = np.concatenate([[df[VOLUME].iloc[0]], df[VOLUME].to_numpy()[1:][valid]])
fev1 = float(np.interp(1.0, elapsed, volume_at_step))
fev1_flow = float(np.interp(fev1, df[VOLUME], df[FLOW_EXP]))

# Landmark points as data sources, so the hover reads the same columns as the loops
source_pef = ColumnDataSource({VOLUME: [pef_volume], FLOW_LABEL: [pef_flow]})
source_fev1 = ColumnDataSource({VOLUME: [fev1], FLOW_LABEL: [fev1_flow]})

p = figure(
    width=3200,
    height=1800,
    title="spirometry-flow-volume · python · bokeh · anyplot.ai",
    x_axis_label=VOLUME,
    y_axis_label=FLOW_LABEL,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# Diagnostic gap: shade between measured and predicted expiratory limbs
pred_exp_interp = np.interp(df[VOLUME], df[VOLUME_PRED], df[FLOW_PRED_EXP])
patch_vol = np.concatenate([df[VOLUME], df[VOLUME][::-1]])
patch_flow = np.concatenate([df[FLOW_EXP], pred_exp_interp[::-1]])
p.patch(x=patch_vol, y=patch_flow, fill_color=BRAND, fill_alpha=0.10, line_color=None)

# Zero-flow reference line
p.line(
    x=[-0.05 * max(fvc, fvc_pred), max(fvc, fvc_pred) * 1.06],
    y=[0, 0],
    line_color=INK_MUTED,
    line_width=2,
    line_dash="dotted",
)

# Predicted normal loop (dashed, background)
r_pred = p.line(
    x=VOLUME,
    y=FLOW_LABEL,
    source=source_predicted,
    line_color=PREDICTED,
    line_width=5,
    line_dash="dashed",
    line_alpha=0.85,
)

# Measured loop (solid, foreground)
r_meas = p.line(x=VOLUME, y=FLOW_LABEL, source=source_measured, line_color=BRAND, line_width=6)

# PEF focal marker + label
r_pef = p.scatter(
    x=VOLUME, y=FLOW_LABEL, source=source_pef, size=26, fill_color=ACCENT_PEF, line_color=PAGE_BG, line_width=4
)
p.add_layout(
    Label(
        x=pef_volume,
        y=pef_flow,
        text=f"PEF = {pef:.1f} L/s",
        text_font_size="30pt",
        text_color=ACCENT_PEF,
        text_font_style="bold",
        x_offset=60,
        y_offset=-200,
    )
)

# FEV1 marker + label
r_fev1 = p.scatter(
    x=VOLUME, y=FLOW_LABEL, source=source_fev1, size=22, fill_color=ACCENT_FEV1, line_color=PAGE_BG, line_width=4
)
p.add_layout(
    Label(
        x=fev1,
        y=0,
        text=f"FEV1 = {fev1:.1f} L",
        text_font_size="30pt",
        text_color=ACCENT_FEV1,
        text_font_style="bold",
        text_align="right",
        text_baseline="top",
        x_offset=-10,
        y_offset=-24,
    )
)

# Clinical values box — placed in the empty upper region, clear of both limbs
clinical_text = f"FVC = {fvc:.1f} L\nFEV1 = {fev1:.1f} L\nFEV1/FVC = {fev1 / fvc:.0%}\nPEF = {pef:.1f} L/s"
p.add_layout(
    Label(
        x=fvc * 0.71,
        y=pef * 1.01,
        text=clinical_text,
        text_font_size="28pt",
        text_color=INK,
        text_font_style="bold",
        text_baseline="top",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.92,
        border_line_color=INK_SOFT,
        border_line_alpha=0.35,
        padding=18,
    )
)

# Legend
legend = Legend(
    items=[LegendItem(label="Measured", renderers=[r_meas]), LegendItem(label="Predicted Normal", renderers=[r_pred])],
    location="bottom_right",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_width=70,
    glyph_height=34,
    spacing=16,
    padding=22,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
    border_line_color=INK_SOFT,
    border_line_alpha=0.35,
)
p.add_layout(legend)

# Hover tool — Bokeh's interactive inspection (retained in the HTML artifact)
hover_html = (
    f'<div style="font-size:30pt;color:{INK};background:{ELEVATED_BG};padding:8px 14px;border:2px solid {INK_SOFT};">'
    f"Volume (L): @{{{VOLUME}}}{{0.00}}<br>Flow (L/s): @{{{FLOW_LABEL}}}{{0.00}}</div>"
)
p.add_tools(HoverTool(renderers=[r_meas, r_pred, r_pef, r_fev1], tooltips=hover_html, mode="mouse"))

# Style — theme-adaptive chrome
p.title.text_font_size = "50pt"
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

# Grid — subtle y-grid only for reading flow values
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Backgrounds
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save — write interactive HTML, then screenshot via headless Chrome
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
# CDP override forces an exact W×H viewport regardless of outer window chrome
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
