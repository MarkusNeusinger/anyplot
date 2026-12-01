""" anyplot.ai
heatmap-cohort-retention: Cohort Retention Heatmap
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper
from bokeh.plotting import figure
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (cohort retention is one continuous scale, so only the ramp below is drawn)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot), low → high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


# Constants
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(hex_color):
    """Relative luminance (0 to 1) of a #RRGGBB color."""
    if not hex_color.startswith("#"):
        return 1.0  # a missing cell has no fill; its (empty) text is irrelevant
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
COHORT = "Signup cohort"  # role: cohort
PERIOD = "Months since signup"  # role: period
RETENTION = "Retention (%)"  # role: retention_rate
COHORT_SIZE = "Cohort size (users)"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
# Monthly SaaS signup cohorts Jan–Oct 2024, one row per observed cohort-period cell
np.random.seed(42)
cohort_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]
cohort_sizes = np.random.randint(800, 2500, size=len(cohort_names))
n_periods = 10
rows = []
for i, name in enumerate(cohort_names):
    rate = 100.0
    base_decay = np.random.uniform(0.65, 0.80)
    for period in range(n_periods - i):
        if period > 0:
            rate = max(rate * (base_decay + np.random.uniform(-0.05, 0.05)), 2.0)
        rows.append({COHORT: f"{name} 2024", PERIOD: period, RETENTION: rate, COHORT_SIZE: int(cohort_sizes[i])})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
cohorts = list(df[COHORT].unique())
periods = sorted(df[PERIOD].dropna().unique())
sizes = df.groupby(COHORT, sort=False)[COHORT_SIZE].first()
x_labels = [f"Month {int(k)}" for k in periods]
y_labels = [f"{c} (n={sizes[c]:,})" for c in cohorts]
label_of = dict(zip(cohorts, y_labels, strict=False))

cell_colors = [ramp_color(SEQ_FIELDS, v / 100) for v in df[RETENTION]]
source = ColumnDataSource(
    data={
        "x": [f"Month {int(k)}" for k in df[PERIOD]],
        "y": [label_of[c] for c in df[COHORT]],
        "value": df[RETENTION].tolist(),
        "text": [f"{v:.1f}%" if math.isfinite(v) else "" for v in df[RETENTION]],
        "text_color": ["#FFFFFF" if luminance(c) < 0.18 else "#1A1A17" for c in cell_colors],
    }
)

# Sequential color mapper over the fixed 0–100 % domain, sampled from the Imprint ramp
ANYPLOT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]
mapper = LinearColorMapper(palette=ANYPLOT_SEQ256, low=0, high=100)

# Figure — square 2400×2400 canvas for symmetric heatmap
TITLE = "heatmap-cohort-retention · python · bokeh · anyplot.ai"
W, H = 2400, 2400
p = figure(
    width=W,
    height=H,
    x_range=x_labels,
    y_range=list(reversed(y_labels)),
    title=TITLE,
    x_axis_label=PERIOD,
    y_axis_label=COHORT,
    x_axis_location="above",
    toolbar_location=None,
    min_border_left=290,
    min_border_right=130,
    min_border_top=230,
    min_border_bottom=90,
)

# Heatmap rectangles with Imprint sequential fill; absent cells stay empty
rects = p.rect(
    x="x",
    y="y",
    width=1,
    height=1,
    source=source,
    fill_color=transform("value", mapper),
    line_color=PAGE_BG,
    line_width=2,
)

# HoverTool — Bokeh's distinctive interactive exploration feature
hover = HoverTool(renderers=[rects], tooltips=[("Cohort", "@y"), ("Period", "@x"), ("Retention", "@text")])
p.add_tools(hover)

# Cell text — white on dark cells, near-black on light cells, chosen from each cell's luminance
p.text(
    x="x",
    y="y",
    text="text",
    source=source,
    text_align="center",
    text_baseline="middle",
    text_font_size="22pt",
    text_color="text_color",
    text_font_style="bold",
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.axis.axis_label_text_font_size = "42pt"
p.axis.axis_label_text_font_style = "bold"
p.axis.axis_label_text_color = INK
p.axis.major_label_text_font_size = "30pt"
p.axis.major_label_text_color = INK_SOFT

p.axis.axis_line_color = None
p.axis.major_tick_line_color = None
p.axis.minor_tick_line_color = None
p.grid.grid_line_color = None

# Insight annotation — retention spread across cohorts at an early period (a third of the way in)
key_period = periods[len(periods) // 3]
at_key = df.loc[df[PERIOD] == key_period, RETENTION]
if len(at_key) > 1:
    p.add_layout(
        Label(
            x=1000,
            y=400,
            x_units="screen",
            y_units="screen",
            text=f"Month {int(key_period)} retention: {at_key.min():.0f}%–{at_key.max():.0f}% across cohorts",
            text_font_size="24pt",
            text_color=INK_MUTED,
            text_font_style="italic",
        )
    )

# Color bar with theme-adaptive styling
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=6),
    label_standoff=16,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    title=RETENTION,
    title_text_font_size="30pt",
    title_text_font_style="bold",
    title_text_color=INK,
    title_standoff=20,
    width=50,
    location=(0, 0),
    bar_line_color=None,
    border_line_color=None,
    background_fill_color=PAGE_BG,
)
p.add_layout(color_bar, "right")

# Save HTML (interactive artifact) then screenshot with headless Chrome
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
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Use CDP to force exact viewport dimensions (avoids outer-window-vs-viewport discrepancy)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
