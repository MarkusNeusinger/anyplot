""" anyplot.ai
pp-basic: Probability-Probability (P-P) Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Band, ColorBar, ColumnDataSource, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from bokeh.transform import transform
from scipy import stats
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint diverging colormap — matte-red <-> theme midpoint <-> blue (signed deviation)
mid_hex = "#FAF8F1" if THEME == "light" else "#1A1A17"
red_rgb = np.array([0xAE, 0x30, 0x30])
blue_rgb = np.array([0x44, 0x67, 0xA3])
mid_rgb = np.array([int(mid_hex[i : i + 2], 16) for i in (1, 3, 5)])
ramp_t = np.linspace(0, 1, 128)[:, None]
div_rgb = np.vstack([red_rgb * (1 - ramp_t) + mid_rgb * ramp_t, mid_rgb * (1 - ramp_t) + blue_rgb * ramp_t])
IMPRINT_DIV256 = ["#%02X%02X%02X" % tuple(c) for c in div_rgb.round().astype(int)]

# Constants
DISTRIBUTIONS = {"normal": stats.norm}  # theoretical distributions the plot can fit, by name

# Columns: set these to your table's column names
OBSERVED = "Bolt tensile strength (MPa)"  # role: observed
DISTRIBUTION = "Theoretical distribution"  # role: theoretical_distribution

# Data: replace this block with your own table, for example df = pd.read_csv("bolts.csv")
# Manufacturing QC: bolt tensile strength (right-skewed vs. a normal reference)
np.random.seed(42)
bolt_strength = np.random.normal(loc=850, scale=45, size=200) + np.random.exponential(scale=15, size=200)
df = pd.DataFrame({OBSERVED: bolt_strength, DISTRIBUTION: "normal"})

# Plot: reads only df and the constants above
DEVIATION = "Empirical − Theoretical"
THEORETICAL = "Theoretical cumulative probability"
EMPIRICAL = "Empirical cumulative probability"
RANK = "Rank"
UPPER = "KS upper bound"
LOWER = "KS lower bound"

dist_name = str(df[DISTRIBUTION].iloc[0])
dist = DISTRIBUTIONS.get(dist_name, stats.norm)
pp = df.dropna(subset=[OBSERVED]).sort_values(OBSERVED).reset_index(drop=True)
n = len(pp)
params = dist.fit(pp[OBSERVED])
pp[RANK] = np.arange(1, n + 1)
pp[EMPIRICAL] = pp[RANK] / (n + 1)
pp[THEORETICAL] = dist.cdf(pp[OBSERVED], *params)
pp[DEVIATION] = pp[EMPIRICAL] - pp[THEORETICAL]

# Kolmogorov-Smirnov 95% confidence band, clipped to [0, 1]
ks_bound = 1.36 / np.sqrt(n)
band_x = np.linspace(0, 1, 200)
band = pd.DataFrame(
    {THEORETICAL: band_x, UPPER: np.clip(band_x + ks_bound, 0, 1), LOWER: np.clip(band_x - ks_bound, 0, 1)}
)
band_source = ColumnDataSource(band)
source = ColumnDataSource(pp)

max_dev = float(pp[DEVIATION].abs().max())
color_mapper = LinearColorMapper(palette=IMPRINT_DIV256, low=-max_dev, high=max_dev)

# Figure — square canvas preserves the diagonal's visual meaning
p = figure(
    width=2400,
    height=2400,
    title="pp-basic · python · bokeh · anyplot.ai",
    x_axis_label=f"{THEORETICAL} ({dist_name.capitalize()} fit)",
    y_axis_label=EMPIRICAL,
    x_range=(-0.02, 1.02),
    y_range=(-0.02, 1.02),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# KS confidence band (muted structural layer, sits behind the data)
ks_band = Band(
    base=THEORETICAL,
    upper=UPPER,
    lower=LOWER,
    source=band_source,
    fill_alpha=0.10,
    fill_color=MUTED,
    line_color=MUTED,
    line_alpha=0.3,
    line_width=2,
)
p.add_layout(ks_band)

# 45-degree reference line — perfect-fit baseline (neutral anchor)
p.line([0, 1], [0, 1], line_color=INK, line_width=4, line_dash="dashed", line_alpha=0.55)

# Data points colored by signed deviation from the diagonal
scatter = p.scatter(
    x=THEORETICAL,
    y=EMPIRICAL,
    source=source,
    size=22,
    fill_color=transform(DEVIATION, color_mapper),
    fill_alpha=0.65,
    line_color=MUTED,  # soft ink ring keeps near-zero-deviation points legible
    line_alpha=0.7,
    line_width=1.5,
)

# HoverTool — Bokeh-distinctive interactive inspection
hover = HoverTool(
    renderers=[scatter],
    tooltips=[
        (OBSERVED, f"@{{{OBSERVED}}}{{0.1}}"),
        (RANK, f"@{{{RANK}}}"),
        (THEORETICAL, f"@{{{THEORETICAL}}}{{0.000}}"),
        (EMPIRICAL, f"@{{{EMPIRICAL}}}{{0.000}}"),
        (DEVIATION, f"@{{{DEVIATION}}}{{+0.000}}"),
    ],
    mode="mouse",
)
p.add_tools(hover)

# Colorbar legend for the continuous deviation encoding
color_bar = ColorBar(
    color_mapper=color_mapper,
    title=DEVIATION,
    title_text_font_size="30pt",
    title_text_color=INK_SOFT,
    title_text_font_style="normal",
    major_label_text_font_size="26pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    width=36,
    padding=20,
    bar_line_color=None,
)
p.add_layout(color_bar, "right")

# Style — theme-adaptive chrome
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis[0].ticker.desired_num_ticks = 6
p.yaxis[0].ticker.desired_num_ticks = 6

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save — interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html", title="pp-basic · python · bokeh · anyplot.ai")
save(p)

W, H = 2400, 2400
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
# Pin the viewport exactly; headless Chrome reserves a phantom title-bar height otherwise
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
