""" anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, FactorRange, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from scipy.stats import gaussian_kde
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (the ridge fills use the imprint_seq ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp, marks stops: colored shapes sitting on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
OVERLAP_HEIGHT = 1.7  # ridge height in band heights -> ~70% overlap between neighbours

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (°C)"  # role: value
MONTH = "Month"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
rng = np.random.default_rng(42)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temps = [5, 7, 12, 16, 20, 24, 27, 26, 22, 16, 10, 6]
df = pd.DataFrame(
    {MONTH: np.repeat(months, 200), TEMPERATURE: np.concatenate([rng.normal(mu, 3, 200) for mu in base_temps])}
)

# Plot: reads only df and the constants above
groups = list(df[MONTH].unique())
means = df.groupby(MONTH, sort=False)[TEMPERATURE].mean()
low, high = means.min(), means.max()
SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# x-range fitted to the data support with a small margin
pad = (df[TEMPERATURE].max() - df[TEMPERATURE].min()) * 0.05
x_grid = np.linspace(df[TEMPERATURE].min() - pad, df[TEMPERATURE].max() + pad, 300)

xs, ys, xs_line, ys_line, colors, labels, mean_vals = [], [], [], [], [], [], []
for group in reversed(groups):
    values = df.loc[df[MONTH] == group, TEMPERATURE].dropna()
    density = gaussian_kde(values, bw_method="silverman")(x_grid)
    density = density / density.max() * OVERLAP_HEIGHT
    xs.append([x_grid[0], *x_grid, x_grid[-1]])
    ys.append([(group, float(v)) for v in np.concatenate([[0], density, [0]])])
    # Curve-only outline, without the flat baseline under empty regions
    xs_line.append(list(x_grid))
    ys_line.append([(group, float(v)) for v in density])
    colors.append(ramp_color(SEQ_MARKS, (means[group] - low) / (high - low)))
    labels.append(group)
    mean_vals.append(round(float(means[group]), 1))

source = ColumnDataSource(
    {"xs": xs, "ys": ys, "xs_line": xs_line, "ys_line": ys_line, "color": colors, "group": labels, "mean": mean_vals}
)

# 3200 x 1800 px landscape canvas. The blank top factor leaves room above the
# first ridge's peak, a small absolute padding keeps a little air below the last one.
p = figure(
    width=3200,
    height=1800,
    title="ridgeline-basic · python · bokeh · anyplot.ai",
    x_axis_label=TEMPERATURE,
    y_axis_label=MONTH,
    y_range=FactorRange(factors=[*groups[::-1], " "], range_padding=0.25, range_padding_units="absolute"),
    toolbar_location=None,  # the default toolbar would shrink the saved PNG below `height=`
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=260,
)

patches = p.patches("xs", "ys", fill_color="color", fill_alpha=0.85, line_color=None, source=source)
p.multi_line("xs_line", "ys_line", line_color=INK_SOFT, line_width=1.5, source=source)
p.add_tools(HoverTool(renderers=[patches], tooltips=[(MONTH, "@group"), ("Mean", "@mean °C")]))

color_bar = ColorBar(
    color_mapper=LinearColorMapper(palette=SEQ256, low=low, high=high),
    width=24,
    location=(0, 0),
    title="Mean °C",
    title_text_font_size="30pt",
    title_text_color=INK,
    major_label_text_font_size="26pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    border_line_color=None,
    major_tick_line_color=INK_SOFT,
)
p.add_layout(color_bar, "right")

# Style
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
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.05
p.xaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.x_range.start = float(x_grid[0])
p.x_range.end = float(x_grid[-1])
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save: interactive HTML, then a headless Chrome screenshot of it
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
# Paint the page in the theme color so no light edge line shows through
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
