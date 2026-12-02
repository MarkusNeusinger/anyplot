""" anyplot.ai
strip-basic: Basic Strip Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
JITTER_SEED = 7  # layout only: the sideways offsets are random but reproducible
JITTER_WIDTH = 0.25  # half-width of the sideways spread, in category units (spec: 0.1-0.3)

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Survey Score (1–10)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
rng = np.random.default_rng(42)
departments = ["Engineering", "Marketing", "Sales", "HR"]
counts = [45, 38, 52, 30]
means = [7.2, 6.8, 7.5, 8.0]
spreads = [1.5, 1.8, 1.2, 1.0]
df = pd.DataFrame(
    {
        DEPARTMENT: np.repeat(departments, counts),
        SCORE: np.concatenate(
            [np.clip(rng.normal(m, s, n), 1, 10) for m, s, n in zip(means, spreads, counts, strict=True)]
        ),
    }
)

# Plot: reads only df and the constants above
groups = list(df[DEPARTMENT].unique())
position = {g: i for i, g in enumerate(groups)}
jitter = np.random.default_rng(JITTER_SEED)
df["x"] = df[DEPARTMENT].map(position) + jitter.uniform(-JITTER_WIDTH, JITTER_WIDTH, len(df))
df["color"] = df[DEPARTMENT].map(lambda g: IMPRINT_PALETTE[position[g] % len(IMPRINT_PALETTE)])
low, high = df[SCORE].min(), df[SCORE].max()
pad = (high - low) * 0.08

p = figure(
    width=3200,
    height=1800,
    title="strip-basic · python · bokeh · anyplot.ai",
    x_axis_label=DEPARTMENT,
    y_axis_label=SCORE,
    x_range=(-0.5, len(groups) - 0.5),
    y_range=(low - pad, high + pad),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

p.scatter(
    x="x", y=SCORE, source=ColumnDataSource(df), size=20, color="color", alpha=0.6, line_color=PAGE_BG, line_width=1.5
)

# Mean reference lines (one legend entry shared across all groups)
means = df.groupby(DEPARTMENT, sort=False)[SCORE].mean()
p.multi_line(
    xs=[[i - 0.35, i + 0.35] for i in range(len(groups))],
    ys=[[m, m] for m in means.reindex(groups)],
    line_color=INK_SOFT,
    line_width=4,
    legend_label="Group Mean",
)

# Text sizes for 3200x1800 px (bokeh 'pt' strings rendered through headless Chrome)
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Categorical tick labels on x-axis
p.xaxis.ticker = list(range(len(groups)))
p.xaxis.major_label_overrides = {i: str(g) for i, g in enumerate(groups)}

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

if p.legend:
    p.legend.background_fill_color = ELEVATED_BG
    p.legend.border_line_color = INK_SOFT
    p.legend.label_text_color = INK_SOFT
    p.legend.label_text_font_size = "34pt"
    p.legend.location = "top_right"
    p.legend.glyph_height = 40
    p.legend.glyph_width = 40
    p.legend.label_standoff = 16
    p.legend.spacing = 12
    p.legend.padding = 20

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — window size must match the figure's width/height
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
# Headless Chrome's --window-size sets the OUTER window, which still reserves a
# phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
