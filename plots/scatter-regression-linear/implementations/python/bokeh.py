""" anyplot.ai
scatter-regression-linear: Scatter Plot with Linear Regression
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-26
"""

import os
import sys
import time
from pathlib import Path


sys.path.pop(0)

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Band, ColumnDataSource, HoverTool, Label, Title
from bokeh.plotting import figure
from scipy import stats
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic exception: matte red marks anomalous points; the lavender position 2 is the fitted line
OUTLIER_COLOR = IMPRINT_PALETTE[4]

# Constants
CONFIDENCE = 0.95  # width of the confidence band the spec recommends
OUTLIER_SIGMA = 2  # residuals beyond this many standard deviations are flagged

# Columns: set these to your table's column names
HOURS = "Study hours"  # role: x
SCORE = "Exam score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sessions.csv")
np.random.seed(42)
hours = np.random.uniform(1, 10, 80)
noise = np.random.normal(0, 7, 80)
score = np.clip(45 + 5 * hours + noise, 0, 100)
df = pd.DataFrame({HOURS: hours, SCORE: score})

# Plot
complete = df.dropna(subset=[HOURS, SCORE])  # a missing value draws nothing and joins no fit
x = complete[HOURS].to_numpy(dtype=float)
y = complete[SCORE].to_numpy(dtype=float)
n = len(complete)

# Linear regression, R² and the confidence band of the fitted line
slope, intercept = np.polyfit(x, y, 1)
residuals = y - (slope * x + intercept)
ss_res = np.sum(residuals**2)
r_squared = 1 - ss_res / np.sum((y - y.mean()) ** 2)
se = np.sqrt(ss_res / (n - 2))
t_value = stats.t.ppf((1 + CONFIDENCE) / 2, n - 2)

x_line = np.linspace(x.min(), x.max(), 100)
y_line = slope * x_line + intercept
se_line = se * np.sqrt(1 / n + (x_line - x.mean()) ** 2 / np.sum((x - x.mean()) ** 2))

# Statistical outliers get their own source so they can carry a redundant non-color
# channel (larger size, heavier outline): red against green alone is a CVD confusion pair
is_outlier = np.abs(residuals) > OUTLIER_SIGMA * residuals.std()
fit = complete.assign(Predicted=slope * x + intercept, Residual=residuals)
normal_source = ColumnDataSource(fit[~is_outlier])
outlier_source = ColumnDataSource(fit[is_outlier])
line_source = ColumnDataSource({"x": x_line, "y": y_line})
band_source = ColumnDataSource({"x": x_line, "lower": y_line - t_value * se_line, "upper": y_line + t_value * se_line})

# `width`/`height` are the TOTAL canvas; min_border_* reserve room for the tick and label stack
p = figure(
    width=3200,
    height=1800,
    title="scatter-regression-linear · python · bokeh · anyplot.ai",
    x_axis_label=HOURS,
    y_axis_label=SCORE,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=140,
    min_border_right=50,
)

# Subtitle: sample size and what the band shows
p.add_layout(
    Title(
        text=f"n = {n} study sessions · linear fit with {CONFIDENCE:.0%} confidence band",
        text_font_size="24pt",
        text_font_style="normal",
        text_color=INK_SOFT,
    ),
    "above",
)

p.add_layout(
    Band(
        base="x",
        lower="lower",
        upper="upper",
        source=band_source,
        fill_color=IMPRINT_PALETTE[0],
        fill_alpha=0.15,
        line_color=IMPRINT_PALETTE[0],
        line_alpha=0.2,
        line_width=1,
    )
)

normal_scatter = p.scatter(
    HOURS,
    SCORE,
    source=normal_source,
    size=24,
    color=IMPRINT_PALETTE[0],
    alpha=0.7,
    line_color=PAGE_BG,
    line_width=1,
    legend_label="Data Points",
)
outlier_scatter = p.scatter(
    HOURS,
    SCORE,
    source=outlier_source,
    size=30,
    color=OUTLIER_COLOR,
    alpha=0.85,
    line_color=INK,
    line_width=2.5,
    legend_label=f"Outlier (|residual| > {OUTLIER_SIGMA}σ)",
)

# The fit is drawn last so it runs over the points
p.line("x", "y", source=line_source, line_color=IMPRINT_PALETTE[1], line_width=10, legend_label="Linear Regression")

p.add_tools(
    HoverTool(
        renderers=[normal_scatter, outlier_scatter],
        tooltips=[
            (HOURS, f"@{{{HOURS}}}{{0.0}}"),
            (SCORE, f"@{{{SCORE}}}{{0.0}}"),
            ("Predicted", "@Predicted{0.0}"),
            ("Residual", "@Residual{+0.0}"),
        ],
    )
)

# Equation and R², in the open upper-left corner above the rising line
p.add_layout(
    Label(
        x=x.min(),
        y=y.max() - 0.1 * (y.max() - y.min()),
        text=f"y = {slope:.2f}x + {intercept:.2f}\nR² = {r_squared:.3f}",
        text_font_size="30pt",
        text_color=INK,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.9,
        border_line_color=INK_SOFT,
        border_line_width=1.5,
        border_radius=8,
        padding=14,
    )
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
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

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

p.legend.location = "bottom_right"
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.click_policy = "hide"  # click a legend entry to toggle it in the HTML view

# Save HTML, then screenshot it with headless Chrome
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
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# --window-size sets the OUTER window, so pin the viewport exactly via CDP
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
