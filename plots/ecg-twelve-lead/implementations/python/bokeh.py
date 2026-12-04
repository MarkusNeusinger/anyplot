""" anyplot.ai
ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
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
from scipy.signal import find_peaks
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — brand green is the single ECG trace (position 1, always first).
# The ECG-paper look comes from a red ruling (Imprint matte red #AE3030) over the
# theme background instead of a custom pink paper fill, keeping the brand surface.
BRAND = "#009E73"
ECG_RED = "#AE3030"
GRID_MAJOR_ALPHA = 0.45 if THEME == "light" else 0.50
GRID_MINOR_ALPHA = 0.18 if THEME == "light" else 0.22

# Constants: the ECG standard, true for any recording
MM_PER_S = 25  # paper speed, 25 mm/s
MM_PER_MV = 10  # gain, 10 mm/mV
CAL_MV = 1.0  # calibration pulse height
CAL_MM = 3  # calibration pulse width and left offset in mm of paper
STRIP_S = 2.5  # seconds shown per column; sets the paper scale of the canvas
RHYTHM_REPEATS = 4  # the 2.5 s strip repeated to a 10 s rhythm strip

# Columns: set these to your table's column names
TIME = "time"  # role: time
LEAD_I = "lead_I"  # role: lead_I
LEAD_II = "lead_II"  # role: lead_II
LEAD_III = "lead_III"  # role: lead_III
LEAD_AVR = "lead_aVR"  # role: lead_aVR
LEAD_AVL = "lead_aVL"  # role: lead_aVL
LEAD_AVF = "lead_aVF"  # role: lead_aVF
LEAD_V = ["lead_V1", "lead_V2", "lead_V3", "lead_V4", "lead_V5", "lead_V6"]  # role: lead_V

# Standard clinical 3x4 layout, one row per line
CLINICAL_LAYOUT = [
    [LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3]],
    [LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4]],
    [LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5]],
]
RHYTHM_LEAD = LEAD_II
LEAD_COLUMNS = [LEAD_I, LEAD_II, LEAD_III, LEAD_AVR, LEAD_AVL, LEAD_AVF, *LEAD_V]

# Data: replace this block with your own table, for example df = pd.read_csv("ecg.csv")
np.random.seed(42)
sampling_rate = 1000
n_samples = 2500
t = np.arange(n_samples) / sampling_rate
beat_interval = 60.0 / 72
beat_centers = np.arange(beat_interval / 2, n_samples / sampling_rate, beat_interval)

# Gaussian pulse parameters: (center_offset, sigma, amplitude)
p_wave_params = [(-0.18, 0.012, 0.15), (-0.15, 0.012, 0.10)]
qrs_params = [(-0.04, 0.004, -0.10), (0.0, 0.004, 1.20), (0.03, 0.004, -0.25)]
t_wave_params = [(0.20, 0.025, 0.30)]

# Lead transformation factors (approximate Einthoven/Goldberger/Wilson relations)
lead_transforms = {
    "lead_I": {"scale": 0.65, "invert": False, "p_scale": 0.8, "t_scale": 0.7},
    "lead_II": {"scale": 1.0, "invert": False, "p_scale": 1.0, "t_scale": 1.0},
    "lead_III": {"scale": 0.55, "invert": False, "p_scale": 0.5, "t_scale": 0.6},
    "lead_aVR": {"scale": 0.75, "invert": True, "p_scale": 0.9, "t_scale": 0.8},
    "lead_aVL": {"scale": 0.45, "invert": False, "p_scale": 0.6, "t_scale": 0.5},
    "lead_aVF": {"scale": 0.70, "invert": False, "p_scale": 0.7, "t_scale": 0.8},
    "lead_V1": {"scale": 0.80, "invert": True, "p_scale": 0.3, "t_scale": 0.4},
    "lead_V2": {"scale": 1.10, "invert": False, "p_scale": 0.4, "t_scale": 0.5},
    "lead_V3": {"scale": 1.15, "invert": False, "p_scale": 0.5, "t_scale": 0.6},
    "lead_V4": {"scale": 1.10, "invert": False, "p_scale": 0.7, "t_scale": 0.8},
    "lead_V5": {"scale": 0.90, "invert": False, "p_scale": 0.8, "t_scale": 0.9},
    "lead_V6": {"scale": 0.70, "invert": False, "p_scale": 0.9, "t_scale": 0.8},
}


def synth_beat(params):
    """Sum Gaussian P-QRS-T complexes at each beat center for one lead."""
    signal = np.zeros(n_samples)
    for center in beat_centers:
        shifted = t - center
        for offset, sigma, amp in p_wave_params:
            signal += amp * params["p_scale"] * np.exp(-((shifted - offset) ** 2) / (2 * sigma**2))
        for offset, sigma, amp in qrs_params:
            signal += amp * params["scale"] * np.exp(-((shifted - offset) ** 2) / (2 * sigma**2))
        for offset, sigma, amp in t_wave_params:
            signal += amp * params["t_scale"] * np.exp(-((shifted - offset) ** 2) / (2 * sigma**2))
    if params["invert"]:
        signal = -signal
    return signal + np.random.normal(0, 0.015, n_samples)


df = pd.DataFrame({TIME: t, **{name: synth_beat(lead_transforms[name]) for name in LEAD_COLUMNS}})

# Plot: reads only df and the constants above
step = df[TIME].diff().median()
duration = df[TIME].iloc[-1] + step
rhythm_t = np.concatenate([df[TIME] + k * duration for k in range(RHYTHM_REPEATS)])
rhythm_signal = np.tile(df[RHYTHM_LEAD].to_numpy(), RHYTHM_REPEATS)

# Heart rate from the R peaks of the rhythm lead
r_peaks, _ = find_peaks(df[RHYTHM_LEAD], height=0.5 * df[RHYTHM_LEAD].max(), distance=max(1, int(0.3 / step)))
heart_rate = round(len(r_peaks) / duration * 60)

# Canvas 3200x1800: title band + 3 rows of strips + rhythm strip; 1 mm of paper is the same
# number of pixels in x and y, so the ruling cells are square and 25 mm/s matches 10 mm/mV
canvas_w = 3200
cols = len(CLINICAL_LAYOUT[0])
panel_w = canvas_w // cols
px_per_mm = panel_w / (max(duration, STRIP_S) * MM_PER_S)
panel_h = round(30 * px_per_mm)
rhythm_h = round(40 * px_per_mm)
title_h = 1800 - len(CLINICAL_LAYOUT) * panel_h - rhythm_h
mv_per_px = 1 / (px_per_mm * MM_PER_MV)
cal_x0 = CAL_MM / 2 / MM_PER_S
cal_x1 = cal_x0 + CAL_MM / MM_PER_S


rhythm_df = pd.DataFrame({TIME: rhythm_t, RHYTHM_LEAD: rhythm_signal})

# One loop over the 12 lead strips and the full-width rhythm strip: 1 mm minor and 5 mm major
# grid lines come from bokeh's own grid
rows = [*CLINICAL_LAYOUT, [RHYTHM_LEAD]]
figures = []
for row_idx, lead_row in enumerate(rows):
    is_rhythm = row_idx == len(CLINICAL_LAYOUT)
    width = canvas_w // len(lead_row)
    height = rhythm_h if is_rhythm else panel_h
    x_end = duration * RHYTHM_REPEATS if is_rhythm else duration
    half = height / 2 * mv_per_px
    fig_row = []
    for col_idx, lead in enumerate(lead_row):
        p = figure(
            width=width,
            height=height,
            x_range=Range1d(0, x_end),
            y_range=Range1d(-half, half),
            toolbar_location=None,
            min_border=0,
        )
        p.xaxis.visible = False
        p.yaxis.visible = False
        p.xaxis.ticker = SingleIntervalTicker(interval=5 / MM_PER_S, num_minor_ticks=5)
        p.yaxis.ticker = SingleIntervalTicker(interval=5 / MM_PER_MV, num_minor_ticks=5)
        for grid in (p.xgrid, p.ygrid):
            grid.grid_line_color = ECG_RED
            grid.grid_line_alpha = GRID_MAJOR_ALPHA
            grid.grid_line_width = 2
            grid.minor_grid_line_color = ECG_RED
            grid.minor_grid_line_alpha = GRID_MINOR_ALPHA
            grid.minor_grid_line_width = 1
        p.background_fill_color = PAGE_BG
        p.border_fill_color = PAGE_BG
        p.outline_line_color = ECG_RED
        p.outline_line_width = 1
        p.outline_line_alpha = GRID_MAJOR_ALPHA

        strip = (rhythm_df if is_rhythm else df)[[TIME, lead]].rename(columns={lead: "mV"})
        line = p.line(x=TIME, y="mV", source=ColumnDataSource(strip), line_color=BRAND, line_width=3.0, line_alpha=0.95)
        p.add_tools(
            HoverTool(renderers=[line], tooltips=[(TIME, f"@{TIME}{{0.000}}"), ("mV", "@mV{0.00}")], mode="vline")
        )
        p.add_layout(
            Label(
                x=duration * 0.01,
                y=half * 0.7,
                text=lead.removeprefix("lead_") + (" (Rhythm)" if is_rhythm else ""),
                text_font_size="34pt",
                text_font_style="bold",
                text_color=INK,
            )
        )
        # 1 mV calibration pulse at the start of the leftmost column
        if col_idx == 0 and not is_rhythm:
            p.line(
                x=[cal_x0, cal_x0, cal_x1, cal_x1],
                y=[0.0, CAL_MV, CAL_MV, 0.0],
                line_color=INK_SOFT,
                line_width=3,
                line_alpha=0.85,
            )
        fig_row.append(p)
    figures.append(fig_row)

# Title band
p_title = figure(width=canvas_w, height=title_h, toolbar_location=None, x_range=Range1d(0, 1), y_range=Range1d(0, 1))
p_title.add_layout(
    Label(
        x=0.5,
        y=0.5,
        text="ecg-twelve-lead · python · bokeh · anyplot.ai",
        text_font_size="44pt",
        text_color=INK,
        text_align="center",
    )
)
p_title.add_layout(
    Label(
        x=0.5,
        y=0.1,
        text=f"{MM_PER_S} mm/s  ·  {MM_PER_MV} mm/mV  ·  Normal Sinus Rhythm  ·  {heart_rate} BPM",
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
grid = gridplot(figures[:-1], toolbar_location=None, merge_tools=False)
layout = column(p_title, grid, figures[-1][0], spacing=0, background=PAGE_BG)

# Save — HTML artifact, then screenshot it with headless Chrome (export_png is unreliable here)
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
# Force the rendering viewport to exactly W x H — headless Chrome's window chrome
# otherwise shrinks the captured viewport.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
time.sleep(3)  # let bokeh's JS render the canvas
driver.execute_script(f"document.body.style.margin='0';document.documentElement.style.background='{PAGE_BG}';")
time.sleep(0.3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
