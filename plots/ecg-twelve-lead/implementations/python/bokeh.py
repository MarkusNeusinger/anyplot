"""anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-17
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import column, gridplot
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d, SingleIntervalTicker
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: brand green is the single ECG trace (position 1). The ECG-paper look comes
# from a ruling in Imprint matte red over the theme background instead of an off-palette paper fill.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
TRACE_COLOR = IMPRINT_PALETTE[0]
ECG_RED = IMPRINT_PALETTE[4]
GRID_MAJOR_ALPHA = 0.45 if THEME == "light" else 0.50
GRID_MINOR_ALPHA = 0.18 if THEME == "light" else 0.22

# Constants
PANEL_SECONDS = 2.5  # one strip of the 3x4 grid at 25 mm/s
# ECG paper at 25 mm/s and 10 mm/mV: one 1 mm square
SQUARE_S, SQUARE_MV = 0.04, 0.1
CAL_START, CAL_WIDTH, CAL_MV = 0.02, 0.06, 1.0  # 1 mV calibration pulse in the margin

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
LEAD_I = "I"  # role: lead_I
LEAD_II = "II"  # role: lead_II
LEAD_III = "III"  # role: lead_III
LEAD_AVR = "aVR"  # role: lead_aVR
LEAD_AVL = "aVL"  # role: lead_aVL
LEAD_AVF = "aVF"  # role: lead_aVF
LEAD_V = ["V1", "V2", "V3", "V4", "V5", "V6"]  # role: lead_V

LEADS = [LEAD_I, LEAD_II, LEAD_III, LEAD_AVR, LEAD_AVL, LEAD_AVF, *LEAD_V]
RHYTHM_LEAD = LEAD_II
# Standard clinical 3x4 layout, by column of the grid: limb leads, then the precordial ones
GRID_LAYOUT = [
    [LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3]],
    [LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4]],
    [LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5]],
]

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
np.random.seed(42)
sampling_rate = 1000
duration = 10.0
heart_rate_bpm = 72
beat_interval = 60.0 / heart_rate_bpm
t = np.linspace(0, duration, int(sampling_rate * duration))
beat_centers = np.arange(beat_interval / 2, duration, beat_interval)

# Gaussian pulse parameters: (center_offset, sigma, amplitude)
p_wave_params = [(-0.18, 0.012, 0.15), (-0.15, 0.012, 0.10)]
qrs_params = [(-0.04, 0.004, -0.10), (0.0, 0.004, 1.20), (0.03, 0.004, -0.25)]
t_wave_params = [(0.20, 0.025, 0.30)]

# Lead transformation factors (approximate Einthoven/Goldberger/Wilson relations)
lead_transforms = {
    "I": {"scale": 0.65, "invert": False, "p_scale": 0.8, "t_scale": 0.7},
    "II": {"scale": 1.0, "invert": False, "p_scale": 1.0, "t_scale": 1.0},
    "III": {"scale": 0.55, "invert": False, "p_scale": 0.5, "t_scale": 0.6},
    "aVR": {"scale": 0.75, "invert": True, "p_scale": 0.9, "t_scale": 0.8},
    "aVL": {"scale": 0.45, "invert": False, "p_scale": 0.6, "t_scale": 0.5},
    "aVF": {"scale": 0.70, "invert": False, "p_scale": 0.7, "t_scale": 0.8},
    "V1": {"scale": 0.80, "invert": True, "p_scale": 0.3, "t_scale": 0.4},
    "V2": {"scale": 1.10, "invert": False, "p_scale": 0.4, "t_scale": 0.5},
    "V3": {"scale": 1.30, "invert": False, "p_scale": 0.5, "t_scale": 0.6},
    "V4": {"scale": 1.20, "invert": False, "p_scale": 0.7, "t_scale": 0.8},
    "V5": {"scale": 0.90, "invert": False, "p_scale": 0.8, "t_scale": 0.9},
    "V6": {"scale": 0.70, "invert": False, "p_scale": 0.9, "t_scale": 0.8},
}


def synth_beat(params):
    """Sum Gaussian P-QRS-T complexes at each beat center for one lead."""
    signal = np.zeros(len(t))
    for center in beat_centers:
        for waves, scale in ((p_wave_params, "p_scale"), (qrs_params, "scale"), (t_wave_params, "t_scale")):
            for offset, sigma, amp in waves:
                signal += amp * params[scale] * np.exp(-((t - center - offset) ** 2) / (2 * sigma**2))
    if params["invert"]:
        signal = -signal
    return signal + np.random.normal(0, 0.015, len(t))


df = pd.DataFrame({TIME: t, **{lead: synth_beat(lead_transforms[lead]) for lead in LEADS}})

# Plot: reads only df and the constants above
voltage_limit = np.ceil(np.nanmax(np.abs(df[LEADS].to_numpy())) * 2) / 2
rhythm_seconds = df[TIME].max()
strip = df[df[TIME] <= PANEL_SECONDS]

# Heart rate from the rhythm strip: upward crossings of half the R-wave height
rhythm = df[RHYTHM_LEAD].to_numpy()
threshold = 0.5 * np.nanmax(rhythm)
beats = int(np.sum((rhythm[:-1] < threshold) & (rhythm[1:] >= threshold)))
heart_rate = round(beats * 60 / rhythm_seconds)

# Canvas is a fixed 3200x1800: title band (140) + 3x4 grid (3*390) + rhythm strip (490)
panel_w = 800  # 4 columns * 800 = 3200
panel_h = 390
title_h = 140
rhythm_h = 490

# One entry per strip: lead, label, data, row/column in the grid (None for the rhythm strip), width, height
panels = [
    (lead, lead, strip, (row, col), panel_w, panel_h, PANEL_SECONDS)
    for row, lead_row in enumerate(GRID_LAYOUT)
    for col, lead in enumerate(lead_row)
]
panels.append((RHYTHM_LEAD, f"{RHYTHM_LEAD} (Rhythm)", df, None, panel_w * 4, rhythm_h, rhythm_seconds))

grid_figures = [[None] * len(GRID_LAYOUT[0]) for _ in GRID_LAYOUT]
for lead, label, source_df, cell, width, height, span_s in panels:
    p = figure(
        width=width,
        height=height,
        x_range=Range1d(0, span_s),
        y_range=Range1d(-voltage_limit, voltage_limit),
        toolbar_location=None,
    )
    # ECG-paper ruling: bold every 5 mm (0.2 s, 0.5 mV), fine every 1 mm, as grid lines under the trace
    for axis_grid, step in ((p.xgrid, SQUARE_S), (p.ygrid, SQUARE_MV)):
        axis_grid.ticker = SingleIntervalTicker(interval=step * 5, num_minor_ticks=5)
        axis_grid.grid_line_color = ECG_RED
        axis_grid.grid_line_width = 2
        axis_grid.grid_line_alpha = GRID_MAJOR_ALPHA
        axis_grid.minor_grid_line_color = ECG_RED
        axis_grid.minor_grid_line_width = 1
        axis_grid.minor_grid_line_alpha = GRID_MINOR_ALPHA

    source = ColumnDataSource(source_df)
    line = p.line(x=TIME, y=lead, source=source, line_color=TRACE_COLOR, line_width=3.0, line_alpha=0.95, name=lead)
    p.add_tools(
        HoverTool(
            renderers=[line],
            tooltips=[("Lead", "$name"), ("t", f"@{{{TIME}}}{{0.000}} s"), ("mV", "@$name{0.00}")],
            mode="vline",
        )
    )
    p.add_layout(
        Label(
            x=0.024 * PANEL_SECONDS,
            y=voltage_limit * 0.72,
            text=label,
            text_font_size="24pt",
            text_font_style="bold",
            text_color=INK,
        )
    )

    # 1 mV calibration pulse at the start of the leftmost column
    if cell is not None and cell[1] == 0:
        p.line(
            x=[CAL_START, CAL_START, CAL_START + CAL_WIDTH, CAL_START + CAL_WIDTH],
            y=[0.0, CAL_MV, CAL_MV, 0.0],
            line_color=INK_SOFT,
            line_width=2.5,
            line_alpha=0.8,
        )

    # Hidden axes (clinical convention), theme surface
    p.xaxis.visible = False
    p.yaxis.visible = False
    p.background_fill_color = PAGE_BG
    p.border_fill_color = PAGE_BG
    p.outline_line_color = ECG_RED
    p.outline_line_width = 1
    p.outline_line_alpha = GRID_MAJOR_ALPHA
    p.min_border = 0
    if cell is None:
        p_rhythm = p
    else:
        grid_figures[cell[0]][cell[1]] = p

# Title band
p_title = figure(width=panel_w * 4, height=title_h, toolbar_location=None, x_range=Range1d(0, 1), y_range=Range1d(0, 1))
p_title.add_layout(
    Label(
        x=0.5,
        y=0.52,
        text="ecg-twelve-lead · python · bokeh · anyplot.ai",
        text_font_size="44pt",
        text_color=INK,
        text_align="center",
    )
)
p_title.add_layout(
    Label(
        x=0.5,
        y=0.12,
        text=f"25 mm/s  ·  10 mm/mV  ·  Normal Sinus Rhythm  ·  {heart_rate} BPM",
        text_font_size="26pt",
        text_color=INK_MUTED,
        text_align="center",
    )
)
p_title.xaxis.visible = False
p_title.yaxis.visible = False
p_title.xgrid.grid_line_color = None
p_title.ygrid.grid_line_color = None
p_title.background_fill_color = PAGE_BG
p_title.border_fill_color = PAGE_BG
p_title.outline_line_color = None
p_title.min_border = 0

# Assemble layout (total 3200x1800)
grid = gridplot(grid_figures, toolbar_location=None, merge_tools=False)
layout = column(p_title, grid, p_rhythm, spacing=0, background=PAGE_BG)

# Save: HTML artifact, then screenshot it with headless Chrome (export_png is unreliable here)
output_file(f"plot-{THEME}.html", title="ecg-twelve-lead · python · bokeh · anyplot.ai")
save(layout)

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
# Pin the viewport to W x H: headless Chrome's window chrome otherwise shortens the screenshot
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
time.sleep(3)  # let bokeh's JS render the canvas
driver.execute_script(
    "document.body.style.margin='0';document.documentElement.style.background=arguments[0];"
    "document.body.style.background=arguments[0];",
    PAGE_BG,
)
time.sleep(0.3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
