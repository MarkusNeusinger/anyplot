""" anyplot.ai
heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, LogColorMapper, LogTicker
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (categorical order; this plot only needs the sequential ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells (fields stops), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


ANYPLOT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
AMPLITUDE = "Cycle amplitude (MPa)"  # role: amplitude
MEAN = "Cycle mean stress (MPa)"  # role: mean
COUNT = "Cycle count"  # role: count

# Data: replace this block with your own rainflow matrix, for example df = pd.read_csv("rainflow.csv")
rng = np.random.default_rng(42)
n_bins = 20
amplitude_edges = np.linspace(10, 210, n_bins + 1)
mean_edges = np.linspace(-100, 300, n_bins + 1)
amplitude_centers = (amplitude_edges[:-1] + amplitude_edges[1:]) / 2
mean_centers = (mean_edges[:-1] + mean_edges[1:]) / 2
amplitude_grid, mean_grid = np.meshgrid(amplitude_centers, mean_centers, indexing="ij")

# Dominant low-amplitude cluster, a secondary moderate cluster and rare severe events
density = np.exp(-0.5 * ((amplitude_grid - 40) / 30) ** 2 - 0.5 * ((mean_grid - 80) / 60) ** 2) * 5000
density += np.exp(-0.5 * ((amplitude_grid - 90) / 25) ** 2 - 0.5 * ((mean_grid - 120) / 45) ** 2) * 800
density += np.exp(-0.5 * ((amplitude_grid - 150) / 20) ** 2 - 0.5 * ((mean_grid - 100) / 50) ** 2) * 50
counts = np.round(density).astype(int)
counts[counts < 3] = 0

df = pd.DataFrame({AMPLITUDE: amplitude_grid.ravel(), MEAN: mean_grid.ravel(), COUNT: counts.ravel()})

# Plot: reads only df and the constants above
amp_bin = float(np.diff(np.sort(df[AMPLITUDE].unique())).min())
mean_bin = float(np.diff(np.sort(df[MEAN].unique())).min())
counted = df[df[COUNT] > 0]  # zero-count bins stay empty, so the page shows through
source = ColumnDataSource(counted)

color_mapper = LogColorMapper(palette=ANYPLOT_SEQ256, low=counted[COUNT].min(), high=counted[COUNT].max())

p = figure(
    width=2400,
    height=2400,
    title="heatmap-rainflow · python · bokeh · anyplot.ai",
    x_axis_label=MEAN,
    y_axis_label=AMPLITUDE,
    toolbar_location=None,
    tools="",
    x_range=(df[MEAN].min() - mean_bin, df[MEAN].max() + mean_bin),
    y_range=(df[AMPLITUDE].min() - amp_bin, df[AMPLITUDE].max() + amp_bin),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=200,
)

r = p.rect(
    x=MEAN,
    y=AMPLITUDE,
    width=mean_bin,
    height=amp_bin,
    source=source,
    fill_color={"field": COUNT, "transform": color_mapper},
    line_color=INK_SOFT,
    line_alpha=0.2,
)

color_bar = r.construct_color_bar(
    width=120,
    ticker=LogTicker(),
    label_standoff=24,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    border_line_color=None,
    background_fill_color=PAGE_BG,
    padding=30,
    title=COUNT,
    title_text_font_size="38pt",
    title_text_color=INK,
    title_standoff=40,
)
p.add_layout(color_bar, "right")

p.add_tools(
    HoverTool(
        tooltips=[(AMPLITUDE, f"@{{{AMPLITUDE}}}{{0}}"), (MEAN, f"@{{{MEAN}}}{{0}}"), (COUNT, f"@{{{COUNT}}}")],
        renderers=[r],
    )
)

# Chrome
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

p.xaxis.axis_line_color = None
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.axis.minor_tick_line_color = None

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Annotations: targets come from rules over df (densest bin, highest-amplitude counted bin)
peak = counted.loc[counted[COUNT].idxmax()]
p.add_layout(
    Label(
        x=peak[MEAN],
        y=df[AMPLITUDE].min() - amp_bin * 0.9,
        text=f"↑ Dominant loading cluster (peak {int(peak[COUNT])} cycles)",
        text_font_size="34pt",
        text_color=INK,
        text_font_style="bold",
        text_align="center",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.9,
    )
)
severe = counted.loc[counted[AMPLITUDE].idxmax()]
p.add_layout(
    Label(
        x=severe[MEAN],
        y=severe[AMPLITUDE] + amp_bin * 0.8,
        text="↓ Rare severe events",
        text_font_size="34pt",
        text_color=INK,
        text_font_style="bold",
        text_align="center",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.9,
    )
)

# Save interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html")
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
