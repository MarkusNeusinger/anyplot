"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Prevent this file (bokeh.py) from shadowing the installed bokeh package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: categories take positions 1-4 in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Risk-level colors follow the style guide's semantic exception (good -> green, warning -> amber,
# bad -> red) and stay flat and identical in both themes: the spec asks for green-yellow-orange-red cells.
ZONES = [
    ("Low", 1, 4, "#009E73"),
    ("Medium", 5, 9, "#DDCC77"),
    ("High", 10, 16, "#BD8233"),
    ("Critical", 20, 25, "#AE3030"),
]  # risk levels of the spec
DARK_INK, LIGHT_INK = "#1A1A17", "#FAF8F1"  # score numbers: dark on green/yellow/orange, light on red
LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost Certain"]
IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]
JITTER = {
    1: [(0, 0)],
    2: [(-0.07, 0.2), (0.07, -0.2)],
    3: [(-0.1, 0.22), (0.1, 0.22), (0, -0.22)],
    4: [(-0.1, 0.22), (0.1, 0.22), (-0.1, -0.22), (0.1, -0.22)],
}  # offsets in cell units for risks that share a cell


# Columns: set these to your table's column names
RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood (Probability of Occurrence)"  # role: likelihood
IMPACT = "Impact (Consequence Severity)"  # role: impact
CATEGORY = "Category"  # role: category
SCORE = "Risk score"  # role: extra

# Data
risks = [
    ("Server Outage", 3, 4, "Technical"),
    ("Data Breach", 2, 5, "Technical"),
    ("Budget Overrun", 4, 3, "Financial"),
    ("Key Staff Loss", 3, 3, "Operational"),
    ("Vendor Failure", 2, 4, "Operational"),
    ("Scope Creep", 4, 2, "Financial"),
    ("Regulatory Change", 2, 3, "Legal"),
    ("Market Shift", 3, 5, "Financial"),
    ("Power Failure", 1, 4, "Technical"),
    ("Supply Delay", 3, 2, "Operational"),
    ("Cyber Attack", 2, 5, "Technical"),
    ("Contract Dispute", 1, 3, "Legal"),
    ("Skill Gap", 4, 2, "Operational"),
    ("Currency Risk", 3, 3, "Financial"),
    ("System Migration", 2, 4, "Technical"),
]
df = pd.DataFrame(risks, columns=[RISK, LIKELIHOOD, IMPACT, CATEGORY])

# Plot
W, H = 2400, 2400
n_levels = len(IMPACT_LEVELS)
max_score = n_levels * len(LIKELIHOOD_LEVELS)
title_str = "heatmap-risk-matrix · python · bokeh · anyplot.ai"

# Background cells: one per (impact, likelihood) pair, colored by score = likelihood x impact
cells = pd.DataFrame(
    [(i + 0.5, j + 0.5, (i + 1) * (j + 1)) for j in range(len(LIKELIHOOD_LEVELS)) for i in range(n_levels)],
    columns=[IMPACT, LIKELIHOOD, SCORE],
)
FILL, WATERMARK = "fill", "watermark"
zone_of = [next(z for z in ZONES if z[1] <= score <= z[2]) for score in cells[SCORE]]
cells[FILL] = [z[3] for z in zone_of]
cells[WATERMARK] = [LIGHT_INK if z[0] == "Critical" else DARK_INK for z in zone_of]
cells["label"] = cells[SCORE].astype(str)
CORNER_X, CORNER_Y = "corner_x", "corner_y"
cells[CORNER_X] = cells[IMPACT] - 0.45
cells[CORNER_Y] = cells[LIKELIHOOD] + 0.45

# Risk markers: placed in their cell, jittered when several risks share it
share = df.groupby([IMPACT, LIKELIHOOD])[RISK].transform("size")
rank = df.groupby([IMPACT, LIKELIHOOD]).cumcount()
offsets = [JITTER[min(int(n), 4)][int(k) % min(int(n), 4)] for n, k in zip(share, rank, strict=True)]
X_POS, Y_POS, SIZE, COLOR = "x_pos", "y_pos", "marker_size", "marker_color"
categories = list(df[CATEGORY].unique())
cat_colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}
df[X_POS] = df[IMPACT] - 0.5 + [ox for ox, _ in offsets]
df[Y_POS] = df[LIKELIHOOD] - 0.5 + [oy for _, oy in offsets]
df[SIZE] = 34 + 18 * (df[LIKELIHOOD] * df[IMPACT]) / max_score
df[COLOR] = df[CATEGORY].map(cat_colors)

p = figure(
    width=W,
    height=H,
    x_range=Range1d(0, n_levels),
    y_range=Range1d(0, len(LIKELIHOOD_LEVELS)),
    title=title_str,
    toolbar_location=None,
    min_border_bottom=60,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

p.rect(
    x=IMPACT,
    y=LIKELIHOOD,
    width=1,
    height=1,
    source=ColumnDataSource(cells),
    fill_color=FILL,
    line_color=PAGE_BG,
    line_width=4,
)

# Risk score in the top-left corner of each cell, clear of the markers
p.text(
    x=CORNER_X,
    y=CORNER_Y,
    text="label",
    source=ColumnDataSource(cells),
    text_align="left",
    text_baseline="top",
    text_font_size="30pt",
    text_font_style="bold",
    text_color=WATERMARK,
    text_alpha=1.0,
)

# Risk markers sized by score
HALO = "halo_size"
df[HALO] = df[SIZE] + 16
df[SCORE] = df[LIKELIHOOD] * df[IMPACT]
risk_source = ColumnDataSource(df)
# Page-colored halo under a dark ring keeps each marker's outline visible on every cell color
p.scatter(x=X_POS, y=Y_POS, source=risk_source, size=HALO, color=LIGHT_INK, line_color=LIGHT_INK)
markers = p.scatter(x=X_POS, y=Y_POS, source=risk_source, size=SIZE, color=COLOR, line_color=DARK_INK, line_width=3)
p.add_tools(
    HoverTool(
        renderers=[markers], tooltips=[(RISK, f"@{{{RISK}}}"), (CATEGORY, f"@{{{CATEGORY}}}"), (SCORE, f"@{{{SCORE}}}")]
    )
)
p.add_layout(
    LabelSet(
        x=X_POS,
        y=Y_POS,
        text=RISK,
        source=risk_source,
        y_offset=-30,
        text_align="center",
        text_baseline="top",
        text_font_size="24pt",
        text_color=INK,
        text_font_style="bold",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.85,
        border_line_color=None,
    )
)

# Axes: descriptive rating terms from the lowest to the highest
ticks = [k + 0.5 for k in range(n_levels)]
p.xaxis.ticker = ticks
p.yaxis.ticker = ticks
p.xaxis.major_label_overrides = dict(zip(ticks, IMPACT_LEVELS, strict=True))
p.yaxis.major_label_overrides = dict(zip(ticks, LIKELIHOOD_LEVELS, strict=True))

# Legends: bokeh Legend objects below the plot, one for the risk zones and one for the categories.
# Dummy glyphs without data carry the keys.
zone_items = []
for zone, lo, hi, zone_color in ZONES:
    key = p.rect(x=[np.nan], y=[np.nan], width=1, height=1, fill_color=zone_color, line_color=INK_SOFT)
    zone_items.append(LegendItem(label=f"{zone} ({lo}–{hi})", renderers=[key]))
cat_items = []
for cat in categories:
    key = p.scatter(x=[np.nan], y=[np.nan], size=30, color=cat_colors[cat], line_color=INK, line_width=2)
    cat_items.append(LegendItem(label=cat, renderers=[key]))

for items, legend_title in ((cat_items, CATEGORY), (zone_items, "Risk zone")):
    legend = Legend(
        items=items,
        orientation="horizontal",
        title=legend_title,
        location="center",
        label_text_font_size="30pt",
        title_text_font_size="32pt",
        title_text_font_style="bold",
        label_text_color=INK_SOFT,
        title_text_color=INK,
        background_fill_color=ELEVATED_BG,
        border_line_color=INK_SOFT,
        glyph_height=44,
        glyph_width=44,
        label_standoff=14,
        spacing=40,
        padding=18,
        margin=10,
    )
    p.add_layout(legend, "below")

# Style — theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

p.xaxis.axis_label = IMPACT
p.yaxis.axis_label = LIKELIHOOD
p.xaxis.axis_label_text_font_size = "38pt"
p.yaxis.axis_label_text_font_size = "38pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "30pt"
p.yaxis.major_label_text_font_size = "30pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.axis.axis_line_color = None
p.axis.major_tick_line_color = None
p.grid.grid_line_color = None

# Save HTML (catalog artifact) then screenshot with headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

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
# CDP override forces an exact W×H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
