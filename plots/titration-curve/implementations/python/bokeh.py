""" anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label, LinearAxis, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution anchor

CURVE_COLOR = IMPRINT_PALETTE[0]  # pH titration curve (first series)
DERIV_COLOR = IMPRINT_PALETTE[2]  # dpH/dV derivative, blue, shared with its axis
ACID_FILL = ANYPLOT_AMBER  # excess acid region (caution semantic)
BASE_FILL = IMPRINT_PALETTE[2]  # excess base region (cool, alkaline semantic)

# Constants
PH_MAX = 14.0  # the pH scale runs from 0 to 14
REGION_SHARE = 0.3  # each excess region shades this share of the volume range

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph
DERIV = "dpH/dV (mL⁻¹)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# 25 mL of 0.1 M HCl titrated with 0.1 M NaOH (strong acid / strong base)
acid_volume_ml = 25.0
acid_conc = 0.1
base_conc = 0.1
eq_volume_ml = acid_volume_ml * acid_conc / base_conc
volumes = np.unique(
    np.concatenate(
        [
            np.linspace(0.1, 24.0, 80),
            np.linspace(24.0, 26.0, 40),  # dense around the equivalence point
            np.linspace(26.0, 50.0, 80),
            [eq_volume_ml],
        ]
    )
)
moles_acid = acid_conc * acid_volume_ml / 1000
excess = (base_conc * volumes / 1000 - moles_acid) / ((acid_volume_ml + volumes) / 1000)  # mol/L, <0 = acid left
ph_values = np.where(
    np.abs(excess) < 1e-9,
    7.0,
    np.where(excess < 0, -np.log10(np.abs(excess) + 1e-300), 14.0 + np.log10(np.abs(excess) + 1e-300)),
)
df = pd.DataFrame({VOLUME: volumes, PH: ph_values})

# Plot: reads only df and the constants above
dph_dv = np.gradient(df[PH].to_numpy(), df[VOLUME].to_numpy())
dph_dv = np.where(np.isfinite(dph_dv), dph_dv, 0.0)
table = df.copy()
table[DERIV] = dph_dv
source = ColumnDataSource(table)

# Equivalence point: where the pH curve is steepest
eq_row = int(np.argmax(dph_dv))
eq_vol = float(df[VOLUME].iloc[eq_row])
eq_ph = float(df[PH].iloc[eq_row])

vol_min, vol_max = float(df[VOLUME].min()), float(df[VOLUME].max())
region = REGION_SHARE * (vol_max - vol_min)

# Canvas: landscape 3200×1800 (hard rule, no deviation)
W, H = 3200, 1800

p = figure(
    width=W,
    height=H,
    x_axis_label=VOLUME,
    y_axis_label=PH,
    y_range=Range1d(0, PH_MAX),
    title="titration-curve · python · bokeh · anyplot.ai",
    toolbar_location=None,  # keep PNG dimensions exact; HTML retains interactivity via output_file
    min_border_bottom=160,  # 34pt tick labels + 42pt axis label
    min_border_left=180,  # 34pt tick labels + 42pt axis label
    min_border_top=110,  # 50pt title
    min_border_right=220,  # right-side dpH/dV axis (label + ticks)
)

# Excess-acid and excess-base regions (strong acid / strong base has no buffer region)
p.add_layout(
    BoxAnnotation(left=vol_min, right=vol_min + region, fill_color=ACID_FILL, fill_alpha=0.14, line_color=None)
)
p.add_layout(
    BoxAnnotation(left=vol_max - region, right=vol_max, fill_color=BASE_FILL, fill_alpha=0.12, line_color=None)
)
for x_mid, y_mid, text in (
    (vol_min + region / 2, 0.27 * PH_MAX, "Excess HCl Region"),
    (vol_max - region / 2, 0.73 * PH_MAX, "Excess NaOH Region"),
):
    p.add_layout(
        Label(
            x=x_mid,
            y=y_mid,
            text=text,
            text_font_size="26pt",
            text_color=INK_MUTED,
            text_align="center",
            text_font_style="italic",
        )
    )

# Secondary y-axis for the derivative (right side)
deriv_max = float(np.max(dph_dv)) * 1.15
p.extra_y_ranges = {"deriv": Range1d(start=-deriv_max * 0.05, end=deriv_max)}
p.add_layout(
    LinearAxis(
        y_range_name="deriv",
        axis_label=DERIV,
        axis_label_text_font_size="42pt",
        axis_label_text_color=DERIV_COLOR,
        major_label_text_font_size="34pt",
        major_label_text_color=DERIV_COLOR,
        axis_line_color=DERIV_COLOR,
        major_tick_line_color=None,
        minor_tick_line_color=None,
    ),
    "right",
)

# Derivative curve (dashed, secondary axis), then the main titration curve (solid, prominent)
p.line(
    x=VOLUME,
    y=DERIV,
    source=source,
    line_width=3,
    color=DERIV_COLOR,
    line_alpha=0.95,
    line_dash="dashed",
    y_range_name="deriv",
    legend_label="dpH/dV",
)
p.line(x=VOLUME, y=PH, source=source, line_width=5, color=CURVE_COLOR, legend_label=PH)

# Equivalence point: dashed vertical line, diamond marker and annotation
p.add_layout(
    Span(
        location=eq_vol, dimension="height", line_color=CURVE_COLOR, line_width=2.5, line_dash="dashed", line_alpha=0.7
    )
)
p.scatter([eq_vol], [eq_ph], size=28, color=CURVE_COLOR, marker="diamond", line_color=PAGE_BG, line_width=2)
p.add_layout(
    Label(
        x=eq_vol,
        y=eq_ph,
        text=f"Equivalence Point\n{eq_vol:.0f} mL, pH {eq_ph:.1f}",
        text_font_size="26pt",
        text_font_style="bold",
        text_color=CURVE_COLOR,
        x_offset=35,
        y_offset=-30,
    )
)

# Neutral pH reference line (midpoint of the pH scale)
p.add_layout(
    Span(
        location=PH_MAX / 2, dimension="width", line_color=INK_MUTED, line_width=1.5, line_dash="dotted", line_alpha=0.4
    )
)

# Hover tooltip (HTML artifact)
p.add_tools(
    HoverTool(
        tooltips=[("Volume", f"@{{{VOLUME}}}{{0.1}} mL"), (PH, f"@{{{PH}}}{{0.2}}")],
        mode="vline",
        line_policy="nearest",
    )
)

# Style: font sizes (bokeh native pixels: 50pt title, 42pt axis, 34pt ticks)
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.title.offset = 10

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_standoff = 18
p.yaxis.axis_label_standoff = 18

# Style: theme-adaptive chrome
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 1.5
p.yaxis.axis_line_width = 1.5
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.ygrid.grid_line_width = 1
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.xgrid.grid_line_width = 1

# Style: legend
p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 50
p.legend.label_standoff = 16
p.legend.spacing = 14
p.legend.padding = 22
p.legend.margin = 20
p.legend.background_fill_alpha = 0.92
p.legend.background_fill_color = ELEVATED_BG
p.legend.label_text_color = INK_SOFT
p.legend.border_line_color = INK_SOFT
p.legend.border_line_width = 1.5

# Save HTML (interactive artifact), then screenshot it via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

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
# Pin the viewport exactly via CDP (headless outer vs inner window differs)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
