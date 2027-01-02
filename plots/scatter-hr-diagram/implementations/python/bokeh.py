""" anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os
import sys
import time
from pathlib import Path


# bokeh.py is the script name — remove its directory from sys.path so that
# `import bokeh` resolves to the installed package, not this file itself.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Label, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # semantic anchor outside the categorical pool: the Sun

# Constants
# Spectral classes, hot to cool, with their temperature range (K). Colors are a semantic
# exception of the Imprint palette (blue = hot, red = cool); markers repeat the class
# so the encoding does not rest on color alone.
SPECTRAL_RANGES = {
    "O": (30000, 50000),
    "B": (10000, 30000),
    "A": (7500, 10000),
    "F": (6000, 7500),
    "G": (5200, 6000),
    "K": (3700, 5200),
    "M": (2400, 3700),
}
SPECTRAL_COLORS = {
    "O": IMPRINT_PALETTE[2],
    "B": IMPRINT_PALETTE[5],
    "A": "#D6E4F7",  # pale blue-white, outside the pool: the class is the color of a white-hot star
    "F": "#F3E7B9",  # pale amber
    "G": ANYPLOT_AMBER,
    "K": IMPRINT_PALETTE[3],
    "M": IMPRINT_PALETTE[4],
}
# Label colors for light theme: the cyan and lavender need darkening on the cream page
SPECTRAL_LABEL_COLORS = (
    {"O": "#2A3D6B", "B": "#1A7A88", "A": "#5578A8", "F": "#8C7A2E", "G": "#8F7A10", "K": "#7A4E12", "M": "#8A2020"}
    if THEME == "light"
    else SPECTRAL_COLORS
)
SPECTRAL_MARKERS = {
    "O": "circle",
    "B": "diamond",
    "A": "hex",
    "F": "inverted_triangle",
    "G": "circle",
    "K": "triangle",
    "M": "square",
}
# Dark edge on light theme keeps near-white A/F stars visible on cream background
MARKER_EDGE = INK_SOFT if THEME == "light" else "#FFFFFF"
MARKER_EDGE_WIDTH = 1.5 if THEME == "light" else 0.5
SUN_NAME = "Sun"  # the reference star, marked apart from the population
SPECTRAL_SIZES = {"A": 18, "F": 18}  # larger markers keep the pale A and F stars visible
DEFAULT_SIZE = 14

# Column constants
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
REGION = "Region"  # role: region
STAR_NAME = "Star"  # role: star_name

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)


def spectral_class(t, classes):
    """Class letter whose range holds the temperature t, among the given letters."""
    return next(c for c in classes if t > SPECTRAL_RANGES[c][0])


temperatures = []
luminosities = []
spectral_types = []
regions = []

# Main sequence (~210 stars) along the Data section's anchors, interpolated in log-log:
# (temperature K, log10 luminosity) = 3000 → -2.5, 5772 → 0, 10000 → 1.6, 35000 → 5, 50000 → 5.6
MS_LOG_T = np.log10([2400, 3000, 5772, 10000, 35000, 50000])
MS_LOG_L = [-3.2, np.log10(0.003), 0.0, np.log10(40), 5.0, 5.6]
for spec_type, (t_min, t_max) in SPECTRAL_RANGES.items():
    temps = np.random.uniform(t_min, t_max, 30)
    for t in temps:
        temperatures.append(t)
        log_lum = np.interp(np.log10(t), MS_LOG_T, MS_LOG_L) + np.random.normal(0, 0.15)
        luminosities.append(10**log_lum)
        spectral_types.append(spec_type)
        regions.append("Main Sequence")

# Red giants (~40 stars)
for _ in range(40):
    t = np.random.uniform(3000, 5500)
    lum = 10 ** np.random.uniform(1.5, 3.5)
    temperatures.append(t)
    luminosities.append(lum)
    spectral_types.append("M" if t < 3700 else ("K" if t < 5200 else "G"))
    regions.append("Red Giants")

# Supergiants (~20 stars)
for _ in range(20):
    t = np.random.uniform(3500, 30000)
    lum = 10 ** np.random.uniform(3.5, 5.5)
    temperatures.append(t)
    luminosities.append(lum)
    spectral_types.append(spectral_class(t, "BAFGK") if t > 3700 else "M")
    regions.append("Supergiants")

# White dwarfs (~30 stars): a narrow sloping band through 0.02 L☉ at 20000 K and 0.0015 L☉ at 10000 K
WD_SLOPE = (np.log10(0.02) - np.log10(0.0015)) / np.log10(2)
for _ in range(30):
    t = 10 ** np.random.uniform(np.log10(8000), np.log10(38000))
    lum = 10 ** (np.log10(0.02) + WD_SLOPE * np.log10(t / 20000) + np.random.normal(0, 0.2))
    temperatures.append(t)
    luminosities.append(lum)
    spectral_types.append(spectral_class(t, "OBAFG") if t > 6000 else "G")
    regions.append("White Dwarfs")

# The Sun: T = 5772 K, L = 1 L☉
names = [None] * len(temperatures) + [SUN_NAME]
temperatures.append(5772)
luminosities.append(1.0)
spectral_types.append("G")
regions.append("Main Sequence")

df = pd.DataFrame(
    {
        STAR_NAME: names,
        TEMPERATURE: temperatures,
        LUMINOSITY: luminosities,
        SPECTRAL_TYPE: spectral_types,
        REGION: regions,
    }
)

# Plot
title_str = "scatter-hr-diagram · python · bokeh · anyplot.ai"

# One HTML text in the theme's colors; the numbers take printf and numeral formats
hover = HoverTool(
    tooltips=(
        f'<div style="font-size:32px; color:{INK}; background:{ELEVATED_BG}; padding:6px 10px; white-space:nowrap">'
        f"@{{{REGION}}}, type @{{{SPECTRAL_TYPE}}}: @{{{TEMPERATURE}}}{{0,0}} K, @{{{LUMINOSITY}}}{{%.3g}} L☉</div>"
    ),
    formatters={f"@{{{TEMPERATURE}}}": "numeral", f"@{{{LUMINOSITY}}}": "printf"},
)

x_hi = df[TEMPERATURE].max() * 1.1
x_lo = df[TEMPERATURE].min() / 1.2
y_hi = df[LUMINOSITY].max() * 6
y_lo = df[LUMINOSITY].min() / 1.5

p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_axis_type="log",
    y_axis_type="log",
    x_range=Range1d(x_hi, x_lo),
    y_range=Range1d(y_lo, y_hi),
    x_axis_label=TEMPERATURE,
    y_axis_label=LUMINOSITY,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
    tools=[hover],
)

# One scatter series per spectral type for individual legend entries
legend_items = []
is_sun = df[STAR_NAME] == SUN_NAME
for spec_type in [c for c in SPECTRAL_RANGES if ((df[SPECTRAL_TYPE] == c) & ~is_sun).any()]:
    src = ColumnDataSource(df[(df[SPECTRAL_TYPE] == spec_type) & ~is_sun])
    marker_size = SPECTRAL_SIZES.get(spec_type, DEFAULT_SIZE)
    renderer = p.scatter(
        x=TEMPERATURE,
        y=LUMINOSITY,
        source=src,
        size=marker_size,
        marker=SPECTRAL_MARKERS[spec_type],
        fill_color=SPECTRAL_COLORS[spec_type],
        line_color=MARKER_EDGE,
        line_width=MARKER_EDGE_WIDTH,
        fill_alpha=0.85,
    )
    legend_items.append(LegendItem(label=f"Type {spec_type}", renderers=[renderer]))

# Legend — 34pt text is readable at 3200×1800
legend = Legend(
    items=legend_items,
    label_text_color=INK_SOFT,
    label_text_font_size="34pt",
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
    border_line_color=INK_SOFT,
    border_line_width=1,
    click_policy="hide",
    title=SPECTRAL_TYPE,
    title_text_color=INK,
    title_text_font_size="36pt",
    title_text_font_style="bold",
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    spacing=12,
    padding=20,
)
p.add_layout(legend, "right")

# Sun reference marker
sun_src = ColumnDataSource(df[is_sun])
p.scatter(
    x=TEMPERATURE,
    y=LUMINOSITY,
    source=sun_src,
    size=44,
    fill_color=ANYPLOT_AMBER,  # distinctive golden reference for the Sun
    line_color=INK,
    line_width=2,
    marker="star",
    fill_alpha=1.0,
)
for _, sun in df[is_sun].iterrows():
    p.add_layout(
        Label(
            x=sun[TEMPERATURE],
            y=sun[LUMINOSITY],
            text=sun[STAR_NAME],
            x_offset=36,
            y_offset=44,
            text_font_size="28pt",
            text_font_style="bold",
            text_color=INK,
            x_units="data",
            y_units="data",
        )
    )

# Region labels — Main Sequence repositioned above dense data cloud
region_labels = [
    ("Main Sequence", 11000, 0.8, INK_MUTED),
    ("Red Giants", 4700, 6000, SPECTRAL_LABEL_COLORS["M"]),
    ("Supergiants", 6000, y_hi * 0.075, SPECTRAL_LABEL_COLORS["B"]),
    ("White Dwarfs", 15000, 0.001, SPECTRAL_LABEL_COLORS["B"]),
]
for label_text, lx, ly, lcolor in region_labels:
    p.add_layout(
        Label(
            x=lx,
            y=ly,
            text=label_text,
            text_font_size="28pt",
            text_font_style="italic",
            text_color=lcolor,
            text_alpha=0.9,
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.85,
            x_units="data",
            y_units="data",
        )
    )

# Spectral class letters along the top
for spec_label, (t_min, t_max) in SPECTRAL_RANGES.items():
    spec_temp = (t_min + t_max) / 2
    p.add_layout(
        Label(
            x=spec_temp,
            y=y_hi * 0.6,
            text=spec_label,
            text_font_size="28pt",
            text_font_style="bold",
            text_color=SPECTRAL_LABEL_COLORS[spec_label],
            text_align="center",
            x_units="data",
            y_units="data",
        )
    )

# Style — theme-adaptive chrome
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # remove full box outline — L-shaped spine (left+bottom) via axis lines

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.ticker = FixedTicker(ticks=[2500, 3000, 4000, 5000, 7000, 10000, 20000, 30000, 40000])
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

# Save HTML then screenshot via headless Chrome
output_file(f"plot-{THEME}.html", title="Hertzsprung-Russell Diagram")
save(p)

# Use CDP setDeviceMetricsOverride — --window-size alone gives 1661 instead of 1800
# in headless=new Chrome because the browser chrome eats part of the requested height.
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()

# Pin PNG to exact dims so the post-render gate passes
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (W, H):
    norm = Image.new("RGB", (W, H), PAGE_BG)
    norm.paste(img, ((W - img.size[0]) // 2, (H - img.size[1]) // 2))
    norm.save(f"plot-{THEME}.png")
