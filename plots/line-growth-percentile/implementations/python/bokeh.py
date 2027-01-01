""" anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import base64
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Patient line: first categorical series (Imprint green — always first)
PATIENT_COLOR = IMPRINT_PALETTE[0]  # #009E73
# Percentile bands: Imprint blue (boys convention)
BAND_COLOR = IMPRINT_PALETTE[2]  # #4467A3

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
WEIGHT = "Weight (kg)"  # role: measurement
PATIENT_WEIGHT = "Patient weight (kg)"  # role: patient_value

# Data: WHO-style weight-for-age reference for boys, 0–36 months; replace with your own table,
# for example df = pd.read_csv("growth.csv") (patient columns are empty where no visit happened)
age_months = np.linspace(0, 36, 73)
median_weight = (
    3.3 + 4.08 * (1 - np.exp(-age_months / 3.18)) + 0.195 * age_months
)  # ~9.6 kg at 12, 12.0 at 24, 14.3 at 36
sd_factor = (
    0.106 + 0.04 * np.exp(-age_months / 4) + 0.0004 * age_months
)  # log-scale spread, so bands are wider above the median
z_scores = [-1.88, -1.28, -0.67, 0.0, 0.67, 1.28, 1.88]
visit_ages = [0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36]
visit_weights = [3.4, 4.3, 5.4, 6.8, 7.8, 9.0, 10.0, 10.8, 11.5, 12.6, 13.8, 14.8]
visit_at = dict(zip(visit_ages, visit_weights, strict=True))
df = pd.DataFrame(
    {
        AGE: age_months,
        **{col: median_weight * np.exp(z * sd_factor) for col, z in zip(PERCENTILES, z_scores, strict=True)},
        PATIENT_AGE: [a if a in visit_at else np.nan for a in age_months],
        PATIENT_WEIGHT: [visit_at.get(a, np.nan) for a in age_months],
    }
)
df[WEIGHT] = median_weight

# Plot: reads only df and the constants above
age = df[AGE].to_numpy()
visits = df.dropna(subset=[PATIENT_AGE, PATIENT_WEIGHT])

p = figure(
    width=3200,
    height=1800,
    title="line-growth-percentile · python · bokeh · anyplot.ai",
    x_axis_label=AGE,
    y_axis_label=WEIGHT,
    toolbar_location=None,  # must be None — toolbar adds ~30–50 px above canvas
    min_border_bottom=160,  # room for 34pt tick labels + 42pt axis label
    min_border_left=180,  # room for 34pt tick labels + 42pt axis label
    min_border_top=110,  # room for 50pt title
    min_border_right=160,  # room for right-margin percentile labels (P3–P97)
)

# Percentile bands — graduated alpha: darker at extremes, lighter near median
band_alphas = [0.55, 0.40, 0.22, 0.22, 0.40, 0.55]

renderers = []
for i, (lower, upper) in enumerate(zip(PERCENTILES[:-1], PERCENTILES[1:], strict=True)):
    src = ColumnDataSource(data={"x": age, "y1": df[lower], "y2": df[upper]})
    r = p.varea(x="x", y1="y1", y2="y2", source=src, fill_color=BAND_COLOR, fill_alpha=band_alphas[i])
    renderers.append(r)

# Percentile lines + right-margin labels
for col in PERCENTILES:
    median = col == PERCENTILES[len(PERCENTILES) // 2]  # median emphasised
    src = ColumnDataSource(data={"x": age, "y": df[col]})
    p.line(
        x="x",
        y="y",
        source=src,
        line_color=BAND_COLOR,
        line_width=5.0 if median else 2.0,
        line_alpha=0.90 if median else 0.50,
    )
    lbl = Label(
        x=age[-1] + 0.6,
        y=df[col].iloc[-1],
        text=col,
        text_font_size="26pt",
        text_color=INK_SOFT,
        text_baseline="middle",
    )
    p.add_layout(lbl)

# Patient trajectory — first categorical series (Imprint green)
patient_src = ColumnDataSource(data={"x": visits[PATIENT_AGE], "y": visits[PATIENT_WEIGHT]})
r_line = p.line(x="x", y="y", source=patient_src, line_color=PATIENT_COLOR, line_width=5)
r_pts = p.scatter(x="x", y="y", source=patient_src, size=20, color=PATIENT_COLOR, line_color="white", line_width=2.5)

# HoverTool for interactive HTML artifact
hover = HoverTool(renderers=[r_pts], tooltips=[(AGE, "@x"), (WEIGHT, "@y")], mode="mouse")
p.add_tools(hover)

# Legend
legend = Legend(
    items=[("Patient (Boy A042)", [r_line, r_pts]), ("WHO-style Reference Bands (P3–P97)", [renderers[2]])],
    location="top_left",
)
p.add_layout(legend)

# --- Typography (canonical bokeh 3200×1800 sizes) ---
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Legend styling
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.92
p.legend.border_line_color = INK_SOFT
p.legend.glyph_height = 45
p.legend.glyph_width = 45
p.legend.spacing = 15
p.legend.padding = 25

# --- Chrome (theme-adaptive) ---
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # L-shaped frame — no box outline

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 1.5
p.yaxis.axis_line_width = 1.5
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.major_tick_line_width = 1.5
p.yaxis.major_tick_line_width = 1.5
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid: solid thin lines at 15% opacity
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

# Axis ranges
p.y_range.start = df[PERCENTILES[0]].min() * 0.8  # a little under the lowest curve
p.x_range.end = age[-1] * 1.07  # extra room for right-margin percentile labels

# --- Save HTML (interactive catalog artifact) ---
output_file(f"plot-{THEME}.html", title="line-growth-percentile · bokeh · anyplot.ai")
save(p)

# --- Screenshot with Selenium (required — export_png fails on this system) ---
W, H = 3200, 1800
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
# Force exact viewport via CDP — avoids headless-chrome window-size capping
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme's page colour so the anti-aliased canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
# CDP screenshot at exact viewport dimensions (bypasses Selenium viewport quirks)
result = driver.execute_cdp_cmd(
    "Page.captureScreenshot", {"format": "png", "fromSurface": True, "captureBeyondViewport": False}
)
Path(f"plot-{THEME}.png").write_bytes(base64.b64decode(result["data"]))
driver.quit()
