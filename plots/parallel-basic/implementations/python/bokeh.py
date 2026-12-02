"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import HoverTool, Legend, LegendItem, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (position 1 is always the first categorical series)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DIMENSIONS = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]  # role: dimension_
SPECIES = "Species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
np.random.seed(42)
n_per_species = 50
# (mean, std) per dimension for each species: Iris-like measurements
profiles = {
    "Setosa": [(5.0, 0.35), (3.4, 0.38), (1.5, 0.17), (0.25, 0.10)],
    "Versicolor": [(5.9, 0.52), (2.8, 0.31), (4.3, 0.47), (1.3, 0.20)],
    "Virginica": [(6.6, 0.64), (3.0, 0.32), (5.5, 0.55), (2.0, 0.27)],
}
frames = []
for species, params in profiles.items():
    columns = {
        dim: np.random.normal(mean, std, n_per_species) for dim, (mean, std) in zip(DIMENSIONS, params, strict=True)
    }
    columns[SPECIES] = species
    frames.append(pd.DataFrame(columns))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
# Normalize each dimension to [0, 1] so no axis is squeezed by larger units
lo, hi = df[DIMENSIONS].min(), df[DIMENSIONS].max()
df_norm = (df[DIMENSIONS] - lo) / (hi - lo)

# Colors by species (Imprint palette, canonical order)
species_list = list(df[SPECIES].unique())
colors = {name: IMPRINT_PALETTE[i] for i, name in enumerate(species_list)}

# Create figure (3200x1800 px landscape canvas)
title = "parallel-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label="Dimension",
    y_axis_label="Normalized Value",
    x_range=(-0.3, len(DIMENSIONS) - 0.5),
    y_range=(-0.05, 1.10),
    toolbar_location=None,  # bokeh's default toolbar adds ~30-50px above the plot
    min_border_bottom=160,  # room for 34pt x-tick labels + 42pt x-axis label
    min_border_left=180,  # room for 34pt y-tick labels + 42pt y-axis label
    min_border_top=110,  # room for 50pt title
    min_border_right=50,
)

# Plot parallel coordinates - one polyline per observation, colored by species.
# line_alpha=0.4 eases the densest crossover region (Sepal Width) while preserving
# the crossing pattern. Each species gets its own multi_line plus an empty opaque,
# thicker line that only serves as the legend key, so the key stays readable on
# both pages. muted_alpha lets a legend click isolate a single species.
x_coords = list(range(len(DIMENSIONS)))
renderers = []
legend_items = []
for name, color in colors.items():
    rows = df_norm[df[SPECIES] == name]
    lines = p.multi_line(
        xs=[x_coords] * len(rows),
        ys=rows.values.tolist(),
        line_color=color,
        line_alpha=0.4,
        line_width=2.5,
        muted_alpha=0.05,
        name=name,
    )
    key = p.line(x=[np.nan], y=[np.nan], line_color=color, line_width=6)
    renderers.append(lines)
    legend_items.append(LegendItem(label=name, renderers=[key, lines]))
p.add_layout(Legend(items=legend_items))

# Hover shows which species a given line belongs to - bokeh's signature interactive feature
hover = HoverTool(renderers=renderers, tooltips=[(SPECIES, "$name")], line_policy="nearest")
p.add_tools(hover)

# Vertical axis line per dimension - bolder than the shared 0.15-alpha grid so
# each of the four parallel-coordinate axes reads as a distinct anchor line.
for x in x_coords:
    p.add_layout(Span(location=x, dimension="height", line_color=INK_SOFT, line_width=2, line_alpha=0.6))

p.legend.click_policy = "mute"
p.legend.title = SPECIES
p.legend.location = "top_right"
p.legend.label_text_font_size = "30pt"
p.legend.title_text_font_size = "32pt"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = None
p.legend.glyph_height = 40
p.legend.glyph_width = 60
p.legend.label_standoff = 16
p.legend.padding = 28
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Custom x-axis labels with original scale ranges
axis_labels = [f"{dim.split(' (')[0]}\n({lo[dim]:.1f}-{hi[dim]:.1f} cm)" for dim in DIMENSIONS]
p.xaxis.ticker = x_coords
p.xaxis.major_label_overrides = dict(enumerate(axis_labels))

# Text sizes and typography for 3200x1800 px canvas - helvetica throughout for
# a deliberate, publication-grade look rather than bokeh's default font stack
p.title.text_font = "helvetica"
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font = "helvetica"
p.yaxis.axis_label_text_font = "helvetica"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font = "helvetica"
p.yaxis.major_label_text_font = "helvetica"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.legend.label_text_font = "helvetica"
p.legend.title_text_font = "helvetica"

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

# Grid styling - subtle; the per-dimension Span lines already mark the x positions
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Save outputs - write HTML then screenshot with headless Chrome (bokeh's export_png
# is unreliable in this environment; see prompts/library/bokeh.md)
output_file(f"plot-{THEME}.html", title=title)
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
# Headless Chrome's --window-size sets the OUTER window (a phantom ~143px
# title bar eats into it even headless), so innerHeight ends up short of H.
# Override the viewport directly via CDP for an exact WxH capture.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
