""" anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-11-30
"""

import io
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from bokeh.resources import CDN
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous ramp for filled cells (fields), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EMBEDDING_DIM = 3  # Takens' time-delay embedding dimension
EMBEDDING_DELAY = 5  # delay in samples


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

TIME = "Time (s)"  # role: time
VALUE = "Lorenz x-component"  # role: value
THRESHOLD = "Threshold ε"  # role: threshold

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
sigma, rho, beta = 10.0, 28.0, 8.0 / 3.0
dt = 0.01
lx, ly, lz = 1.0, 1.0, 1.0
trajectory = []
for _ in range(5000):
    dx = sigma * (ly - lx) * dt
    dy = (lx * (rho - lz) - ly) * dt
    dz = (lx * ly - beta * lz) * dt
    lx, ly, lz = lx + dx, ly + dy, lz + dz
    trajectory.append(lx)
sampled = np.array(trajectory[::10])
df = pd.DataFrame({TIME: np.arange(len(sampled)) * dt * 10, VALUE: sampled})
df[THRESHOLD] = 0.1 * (sampled.max() - sampled.min())  # epsilon: 10 % of the signal range

# Plot
signal = df[VALUE].to_numpy()
n = len(signal) - (EMBEDDING_DIM - 1) * EMBEDDING_DELAY
embedded = np.column_stack([signal[d * EMBEDDING_DELAY : d * EMBEDDING_DELAY + n] for d in range(EMBEDDING_DIM)])
diff = embedded[:, np.newaxis, :] - embedded[np.newaxis, :, :]
dist_matrix = np.sqrt(np.sum(diff**2, axis=2))
dist_normalized = dist_matrix / np.nanmax(dist_matrix)
dist_flipped = dist_normalized[::-1, :]  # row 0 at the bottom, so the diagonal runs bottom-left to top-right

color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=0.0, high=1.0)

p = figure(
    width=2400,
    height=2400,
    title="recurrence-basic · python · bokeh · anyplot.ai",
    x_axis_label="Time index i (sample)",
    y_axis_label="Time index j (sample)",
    toolbar_location=None,
    tools="",
    x_range=(0, n),
    y_range=(0, n),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)
p.image(image=[dist_flipped], x=0, y=0, dw=n, dh=n, color_mapper=color_mapper)

color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=BasicTicker(desired_num_ticks=6),
    label_standoff=16,
    border_line_color=None,
    background_fill_color=PAGE_BG,
    location=(0, 0),
    title="Normalized distance",
    title_text_font_size="34pt",
    title_text_color=INK,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    width=40,
    padding=30,
)
p.add_layout(color_bar, "right")

# Hover through an invisible scatter overlay (the idiomatic way to make an image interactive)
hover_step = max(n // 25, 1)
grid = np.arange(0, n, hover_step)
hover_i, hover_j = np.meshgrid(grid, grid, indexing="ij")
hover_source = ColumnDataSource(
    data={
        "i": hover_i.ravel() + hover_step // 2,
        "j": hover_j.ravel() + hover_step // 2,
        "distance": np.round(dist_normalized[hover_i.ravel(), hover_j.ravel()], 2),
        "recurrent": np.where(dist_matrix[hover_i.ravel(), hover_j.ravel()] <= df[THRESHOLD].iloc[0], "Yes", "No"),
    }
)
overlay = p.scatter(x="i", y="j", source=hover_source, size=hover_step, fill_alpha=0, line_alpha=0)
p.add_tools(
    HoverTool(
        renderers=[overlay],
        tooltips=[
            ("Time i", "@i"),
            ("Time j", "@j"),
            ("Normalized distance", "@distance"),
            ("Recurrent", "@recurrent"),
        ],
    )
)

# Style: theme-adaptive chrome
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
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None
p.axis.minor_tick_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.outline_line_color = INK_SOFT
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML, then screenshot it with headless Chrome (export_png fails with the snap chromedriver shim)
output_file(f"plot-{THEME}.html")
save(p, resources=CDN)

W, H = 2400, 2400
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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
raw = driver.get_screenshot_as_png()
driver.quit()
Image.open(io.BytesIO(raw)).crop((0, 0, W, H)).save(f"plot-{THEME}.png")
