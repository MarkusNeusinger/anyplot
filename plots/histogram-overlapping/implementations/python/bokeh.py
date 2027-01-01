"""anyplot.ai
histogram-overlapping: Overlapping Histograms
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys


# Prevent local bokeh.py from being treated as bokeh module
sys.path = [p for p in sys.path if p not in ("", ".", os.getcwd())]

import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bokeh.io import output_file, save  # noqa: E402
from bokeh.models import ColumnDataSource, HoverTool, Range1d  # noqa: E402
from bokeh.plotting import figure  # noqa: E402
from selenium import webdriver  # noqa: E402
from selenium.webdriver.chrome.options import Options  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LATENCY = "Latency (ms)"  # role: values
REGION = "Region"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv")
rng = np.random.default_rng(7)
df = pd.DataFrame(
    {
        LATENCY: np.concatenate([rng.normal(38, 9, 220), rng.normal(64, 14, 220), rng.normal(96, 18, 220)]),
        REGION: ["US-East"] * 220 + ["EU-West"] * 220 + ["AP-South"] * 220,
    }
)

# Plot: reads only df and the constants above
groups = list(df[REGION].unique())

# Bin edges shared by all groups so bars cover the same intervals
bins = np.linspace(df[LATENCY].min() - 5, df[LATENCY].max() + 5, 32)
counts = {g: np.histogram(df.loc[df[REGION] == g, LATENCY], bins=bins)[0] for g in groups}
means = {g: float(df.loc[df[REGION] == g, LATENCY].mean()) for g in groups}

source = ColumnDataSource({"bin_left": bins[:-1], "bin_right": bins[1:], **counts})
# Counts start at the bars' zero baseline, with headroom for the legend
y_top = max(c.max() for c in counts.values()) * 1.12

# Create figure (3200 x 1800 px, canonical landscape canvas)
p = figure(
    width=3200,
    height=1800,
    title="histogram-overlapping · python · bokeh · anyplot.ai",
    x_axis_label=LATENCY,
    y_axis_label="Frequency",
    tools="pan,wheel_zoom,box_zoom,reset",
    toolbar_location=None,  # default toolbar adds ~30-50px above the plot,
    # shrinking the saved PNG below the canonical height
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
    y_range=Range1d(0, y_top),
)

# Overlapping histograms, one semi-transparent quad layer per group
bars = []
for i, g in enumerate(groups):
    bar = p.quad(
        top=g,
        bottom=0,
        left="bin_left",
        right="bin_right",
        source=source,
        fill_color=IMPRINT_PALETTE[i],
        fill_alpha=0.5,
        line_color=IMPRINT_PALETTE[i],
        line_width=2,
        line_alpha=0.8,
        legend_label=str(g),
        name=str(g),
        muted_alpha=0.05,
    )
    bars.append(bar)

# Dashed mean markers - a subtle focal point per region, distinguishing the
# central tendency of each distribution beyond the raw overlapping bars
for i, g in enumerate(groups):
    p.line(
        x=[means[g], means[g]],
        y=[0, y_top],
        line_color=IMPRINT_PALETTE[i],
        line_dash="dashed",
        line_width=3,
        line_alpha=0.9,
        legend_label=f"{g} mean",
    )

# Configure hover tool
# Only the bar layers answer: the dashed mean lines carry no bin fields, so they open no box
p.add_tools(
    HoverTool(
        renderers=bars, tooltips=[("Group", "$name"), ("Range", "@bin_left ms - @bin_right ms"), ("Count", "@$name")]
    )
)

# Configure text sizes for the 3200x1800 canvas
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
# Drop the full rectangular frame - the bottom/left axis lines already form
# an L-shaped frame, which reads cleaner than a boxed-in plot area
p.outline_line_color = None

p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

# Configure legend - click a label to mute that region's histogram, a
# genuine bokeh-native interaction beyond the static HoverTool tooltips
p.legend.location = "top_right"
p.legend.ncols = 2
p.legend.label_text_font_size = "34pt"
p.legend.spacing = 10
p.legend.padding = 15
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.4
p.legend.border_radius = 6
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = 34
p.legend.glyph_width = 34
p.legend.click_policy = "mute"

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome via Selenium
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
# headless Chrome's --window-size sets the OUTER window, which still reserves
# a phantom title-bar height even headless; pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# paint the page in the theme colour so the anti-aliased canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
