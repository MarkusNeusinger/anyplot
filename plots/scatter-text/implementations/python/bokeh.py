""" anyplot.ai
scatter-text: Scatter Plot with Text Labels Instead of Points
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (position 1 is the brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Column constants
X_DIM = "Embedding Dimension 1"  # role: x
Y_DIM = "Embedding Dimension 2"  # role: y
WORD = "Word"  # role: label
GROUP = "Group"  # role: extra
TEXT_SIZE = "Text size"  # role: extra
TEXT_ALPHA = "Text opacity"  # role: extra

# Data: simulated word embeddings, six topics of everyday words.
# Replace this block with your own table, for example df = pd.read_csv("embeddings.csv")
np.random.seed(42)

n = 30
x = np.zeros(n)
y = np.zeros(n)

# Breakfast words
modern = [0, 1, 2, 8, 9, 10, 18, 20]
for i in modern:
    x[i] = np.random.normal(4, 1.2)
    y[i] = np.random.normal(3, 1.2)

# Circus words
systems = [3, 5, 6, 7, 24]
for i in systems:
    x[i] = np.random.normal(-3, 1.0)
    y[i] = np.random.normal(4, 1.0)

# Bathroom words
functional = [11, 16, 17, 19, 29]
for i, idx in enumerate(functional):
    x[idx] = np.random.normal(-3.5 + i * 0.8, 0.5)
    y[idx] = np.random.normal(-2.5 + i * 0.5, 0.5)

# Desert words
scientific = [4, 12, 13, 21]
for i in scientific:
    x[i] = np.random.normal(1, 1.2)
    y[i] = np.random.normal(-3.5, 1.0)

# Theater words
scripting = [14, 15, 26, 27]
for i in scripting:
    x[i] = np.random.normal(-1, 1.5)
    y[i] = np.random.normal(0.5, 1.5)

# Bicycle words
legacy = [22, 23, 25, 28]
legacy_x_offsets = [0, 0.8, -0.8, 0.4]
for idx, x_off in zip(legacy, legacy_x_offsets, strict=True):
    x[idx] = np.random.normal(3 + x_off, 0.8)
    y[idx] = np.random.normal(-1, 0.8)

# Small jitter on the simulated embedding itself
jitter_x = np.random.normal(0, 0.15, n)
jitter_y = np.random.normal(0, 0.15, n)
jitter_x[[18, 23]] *= 0.5
jitter_y[[18, 23]] *= 0.5
x += jitter_x
y += jitter_y

# Per-group text size and opacity: modern prominent, the others subtler
styles = {
    "breakfast": (modern, ["toast", "oatmeal", "honey", "butter", "pancake", "yogurt", "bagel", "jam"], 38, 0.95),
    "circus": (systems, ["clown", "acrobat", "juggler", "trapeze", "stilts"], 36, 0.85),
    "bathroom": (functional, ["soap", "towel", "sponge", "shampoo", "bathtub"], 34, 0.80),
    "desert": (scientific, ["dune", "cactus", "oasis", "camel"], 37, 0.90),
    "theater": (scripting, ["stage", "curtain", "costume", "rehearsal"], 34, 0.82),
    "bicycle": (legacy, ["pedal", "saddle", "spokes", "handlebar"], 34, 0.80),
}
words = [""] * n
group = [""] * n
size = [""] * n
alpha = [0.0] * n
for name, (members, group_words, pt, opacity) in styles.items():
    for idx, word in zip(members, group_words, strict=True):
        words[idx], group[idx], size[idx], alpha[idx] = word, name, f"{pt}pt", opacity

df = pd.DataFrame({X_DIM: x, Y_DIM: y, WORD: words, GROUP: group, TEXT_SIZE: size, TEXT_ALPHA: alpha})

# Plot
p = figure(
    width=3200,
    height=1800,
    title="scatter-text · python · bokeh · anyplot.ai",
    x_axis_label=X_DIM,
    y_axis_label=Y_DIM,
    tools="pan,wheel_zoom,box_zoom,reset,save",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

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
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

# Text labels as the marks, centered on the exact coordinates, with hover on the glyph itself
words_glyph = p.text(
    x=X_DIM,
    y=Y_DIM,
    text=WORD,
    source=ColumnDataSource(df),
    text_font_size=TEXT_SIZE,
    text_alpha=TEXT_ALPHA,
    text_color=BRAND,
    text_align="center",
    text_baseline="middle",
)
p.add_tools(HoverTool(renderers=[words_glyph], tooltips=[(WORD, f"@{{{WORD}}}"), (GROUP, f"@{{{GROUP}}}")]))

# Save HTML + PNG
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
