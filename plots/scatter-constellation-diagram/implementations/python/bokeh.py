""" anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, LegendItem, LinearColorMapper, Span
from bokeh.plotting import figure
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Continuous ramp (marks: colored points on the page), sampled at 256 even steps for LinearColorMapper
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
I_PHASE = "In-Phase (I)"  # role: i
Q_PHASE = "Quadrature (Q)"  # role: q
IDEAL_I = "Ideal in-phase (I)"  # role: ideal_i
IDEAL_Q = "Ideal quadrature (Q)"  # role: ideal_q

# Data: replace this block with your own table, for example df = pd.read_csv("symbols.csv")
# One row per received symbol: its I/Q position and the ideal point it was sent as (16-QAM, SNR 20 dB)
np.random.seed(42)
levels = np.array([-3, -1, 1, 3])
grid_i, grid_q = np.meshgrid(levels, levels)
n_symbols = 1000
snr_linear = 10 ** (20 / 10)
noise_std = np.sqrt(np.mean(levels**2) / snr_linear)
sent = np.random.randint(0, 16, n_symbols)
df = pd.DataFrame(
    {
        I_PHASE: grid_i.flatten()[sent] + np.random.normal(0, noise_std, n_symbols),
        Q_PHASE: grid_q.flatten()[sent] + np.random.normal(0, noise_std, n_symbols),
        IDEAL_I: grid_i.flatten()[sent],
        IDEAL_Q: grid_q.flatten()[sent],
    }
)

# Plot: reads only df and the constants above
ERROR = "Error magnitude"
df[ERROR] = np.hypot(df[I_PHASE] - df[IDEAL_I], df[Q_PHASE] - df[IDEAL_Q])
ideal = df[[IDEAL_I, IDEAL_Q]].drop_duplicates()
max_amplitude = np.hypot(ideal[IDEAL_I], ideal[IDEAL_Q]).max()
evm_percent = np.sqrt((df[ERROR] ** 2).mean()) / max_amplitude * 100
limit = max(ideal[IDEAL_I].abs().max(), ideal[IDEAL_Q].abs().max()) * 1.5
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=0, high=float(np.nanpercentile(df[ERROR], 95)))

# Figure — square canvas (2400×2400) with equal aspect ratio for constellation geometry
title = "scatter-constellation-diagram · python · bokeh · anyplot.ai"
p = figure(
    width=2400,
    height=2400,
    title=title,
    x_axis_label=I_PHASE,
    y_axis_label=Q_PHASE,
    x_range=(-limit, limit),
    y_range=(-limit, limit),
    match_aspect=True,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Font sizes — canonical bokeh values for 2400×2400 canvas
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

# Chrome — theme-adaptive tokens
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_alpha = 0
p.ygrid.grid_line_alpha = 0

# Decision boundary lines separating 16-QAM symbol regions
for column, dimension in ((IDEAL_I, "height"), (IDEAL_Q, "width")):
    ticks = np.sort(ideal[column].unique())
    for level in (ticks[:-1] + ticks[1:]) / 2:
        p.add_layout(
            Span(
                location=level,
                dimension=dimension,
                line_color=INK_SOFT,
                line_dash="dashed",
                line_width=3,
                line_alpha=0.4,
            )
        )

# Received symbols — color-coded by error magnitude using Imprint sequential cmap
received_source = ColumnDataSource(df)
rx_renderer = p.scatter(
    x=I_PHASE,
    y=Q_PHASE,
    source=received_source,
    size=16,
    alpha=0.45,
    color=transform(ERROR, color_mapper),
    line_color=None,
)

# Ideal constellation points — Imprint matte red as semantic reference marker
ideal_source = ColumnDataSource(ideal)
ideal_renderer = p.scatter(
    x=IDEAL_I, y=IDEAL_Q, source=ideal_source, size=36, color="#AE3030", marker="cross", line_width=7, alpha=0.95
)

# Legend
legend = Legend(
    items=[
        LegendItem(label="Received Symbols (error magnitude)", renderers=[rx_renderer]),
        LegendItem(label="Ideal 16-QAM Points", renderers=[ideal_renderer]),
    ],
    location="bottom_right",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
    padding=20,
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    spacing=12,
)
p.add_layout(legend)

# EVM annotation
evm_label = Label(
    x=-limit * 0.955,
    y=-limit * 0.91,
    text=f"EVM = {evm_percent:.1f}%",
    text_font_size="34pt",
    text_color=INK,
    text_font_style="bold",
)
p.add_layout(evm_label)

# HoverTool for interactive HTML version
hover = HoverTool(
    renderers=[rx_renderer],
    tooltips=[
        ("I / Q", f"@{{{I_PHASE}}}{{0.00}} / @{{{Q_PHASE}}}{{0.00}}"),
        ("Ideal", f"@{{{IDEAL_I}}}{{0}} / @{{{IDEAL_Q}}}{{0}}"),
        ("Error", f"@{{{ERROR}}}{{0.000}}"),
    ],
)
p.add_tools(hover)

# Save HTML artifact
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome — Selenium 4 / Selenium Manager
# Chrome headless subtracts ~143px from the window height for internal overhead,
# so set window to 2543 to get a 2400×2400 viewport (and thus a 2400×2400 PNG).
W, H = 2400, 2400
WIN_H = H + 143
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{WIN_H}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, WIN_H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
