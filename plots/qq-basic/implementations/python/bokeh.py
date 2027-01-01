""" anyplot.ai
qq-basic: Basic Q-Q Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import io
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from PIL import Image
from scipy import stats
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1

# Columns: set this to your table's column name
SAMPLE = "Height (cm)"  # role: sample

# Data: replace this block with your own table, for example df = pd.read_csv("heights.csv")
# Adult heights (cm) with a few planted outliers to showcase Q-Q interpretation
np.random.seed(42)
core = np.random.normal(loc=170, scale=8, size=88)
outliers = np.array([145.0, 147.0, 149.0, 196.0, 199.0, 202.0, 148.0, 198.0, 200.0, 203.0, 145.5, 201.5])
df = pd.DataFrame({SAMPLE: np.concatenate([core, outliers])})

# Plot: reads only df and the constants above
# Theoretical and sample quantiles (standardised to z-scores)
sample_sorted = np.sort(df[SAMPLE].dropna().to_numpy())
n = len(sample_sorted)
probabilities = (np.arange(1, n + 1) - 0.5) / n
theoretical_quantiles = stats.norm.ppf(probabilities)

sample_quantiles = (sample_sorted - sample_sorted.mean()) / sample_sorted.std(ddof=1)

source = ColumnDataSource(
    data={"theoretical": theoretical_quantiles, "sample": sample_quantiles, "value": sample_sorted}
)

# Pointwise 95% confidence envelope for the reference line (order-statistic SE,
# same construction as R's car::qqPlot). It narrows near the median and widens
# in the tails, giving a principled visual cue for which points genuinely
# deviate from normality rather than relying on a text callout.
quantile_se = np.sqrt(probabilities * (1 - probabilities) / n) / stats.norm.pdf(theoretical_quantiles)
z_crit = 1.96
envelope_source = ColumnDataSource(
    data={
        "base": theoretical_quantiles,
        "lower": theoretical_quantiles - z_crit * quantile_se,
        "upper": theoretical_quantiles + z_crit * quantile_se,
    }
)

# Reference line (y=x, bounded to data range)
pad = 0.3
x_min = theoretical_quantiles.min() - pad
x_max = theoretical_quantiles.max() + pad

# Figure — canvas is a hard 3200x1800 contract; min_border_* reserve room for
# the 42pt axis labels + 34pt tick labels so they aren't clipped from the PNG.
p = figure(
    width=3200,
    height=1800,
    title="qq-basic · python · bokeh · anyplot.ai",
    x_axis_label="Theoretical Quantiles",
    y_axis_label="Sample Quantiles",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Confidence envelope drawn first so the line and points sit on top of it
envelope_renderer = p.varea(
    x="base",
    y1="lower",
    y2="upper",
    source=envelope_source,
    fill_color=INK_MUTED,
    fill_alpha=0.18,
    legend_label="95% quantile envelope",
)

# Reference line drawn as a line glyph so it can carry a legend label
reference_renderer = p.line(
    [x_min, x_max],
    [x_min, x_max],
    line_color=INK_SOFT,
    line_width=3,
    line_dash="dashed",
    legend_label="Normal reference",
)

# Q-Q scatter points
points_renderer = p.scatter(
    x="theoretical",
    y="sample",
    source=source,
    size=14,
    color=BRAND,
    alpha=0.75,
    line_color=PAGE_BG,
    line_width=1,
    legend_label="Sample quantiles",
)

# Hover tooltips: one tool per layer, each listing only the fields that layer has
points_hover = HoverTool(
    renderers=[points_renderer],
    tooltips=[("Theoretical Q", "@theoretical{0.00}"), ("Sample Q", "@sample{0.00}"), (SAMPLE, "@value{0.0}")],
)
reference_hover = HoverTool(
    renderers=[reference_renderer], tooltips=[("Normal reference, theoretical Q", "@x{0.00}"), ("Sample Q", "@y{0.00}")]
)
envelope_hover = HoverTool(
    renderers=[envelope_renderer],
    tooltips=[
        ("Theoretical Q", "@base{0.00}"),
        ("95% envelope lower", "@lower{0.00}"),
        ("95% envelope upper", "@upper{0.00}"),
    ],
)
p.add_tools(points_hover, reference_hover, envelope_hover)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # drop the boxed-in frame; left/bottom axis lines are enough

p.title.text_color = INK
p.title.text_font_size = "50pt"

p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

if p.legend:
    p.legend.background_fill_color = ELEVATED_BG
    p.legend.border_line_color = INK_SOFT
    p.legend.label_text_color = INK_SOFT
    p.legend.label_text_font_size = "34pt"
    p.legend.glyph_height = 40
    p.legend.glyph_width = 40
    p.legend.label_standoff = 16
    p.legend.spacing = 12
    p.legend.padding = 20
    p.legend.location = "top_left"
    p.legend.click_policy = "hide"  # toggle envelope / reference / points

# Save HTML (interactive artifact) and screenshot it with headless Chrome.
# bokeh.io.export_png is avoided: it probes /usr/bin/chromedriver, which is a
# snap shim on this box and fails regardless of xvfb — Selenium's own driver
# resolution (Selenium Manager) works instead.
output_file(f"plot-{THEME}.html")
save(p)

# Window is H+200 tall so the browser chrome (present even headless) doesn't
# eat into the bokeh canvas; PIL crops the screenshot back to exactly W x H.
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H + 200}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H + 200)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
raw = driver.get_screenshot_as_png()
driver.quit()
Image.open(io.BytesIO(raw)).crop((0, 0, W, H)).save(f"plot-{THEME}.png")
