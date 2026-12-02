"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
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
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled fields, as (position, hex) stops, low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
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
RIDGE_HEIGHT = 1.7  # tallest density per ridge, in band units: ~70% overlap between adjacent bands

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

# Plot
groups = list(df[MONTH].unique())
mean_by_group = df.groupby(MONTH, sort=False)[TEMPERATURE].mean()
min_t, max_t = mean_by_group.min(), mean_by_group.max()
SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Shared x grid tied to the data support, with a small margin
temp_min, temp_max = df[TEMPERATURE].min(), df[TEMPERATURE].max()
pad = (temp_max - temp_min) * 0.05
x_grid = np.linspace(temp_min - pad, temp_max + pad, 300)

all_xs, all_ys, all_xs_line, all_ys_line, all_colors, all_groups, all_means = [], [], [], [], [], [], []
for group in reversed(groups):
    temps = df.loc[df[MONTH] == group, TEMPERATURE].to_numpy()

    # Gaussian KDE with Silverman's bandwidth rule
    n = len(temps)
    iqr = np.percentile(temps, 75) - np.percentile(temps, 25)
    bandwidth = max(0.9 * min(np.std(temps), iqr / 1.34) * n ** (-0.2), 0.1)
    density = np.exp(-0.5 * ((x_grid[:, None] - temps[None, :]) / bandwidth) ** 2).sum(axis=1)
    density /= n * bandwidth * np.sqrt(2 * np.pi)
    density_normalized = density / density.max() * RIDGE_HEIGHT

    all_xs.append([x_grid[0], *x_grid, x_grid[-1]])
    all_ys.append([(group, float(v)) for v in np.concatenate([[0], density_normalized, [0]])])
    # Curve-only outline so the stroke traces the silhouette, not the baseline
    all_xs_line.append(list(x_grid))
    all_ys_line.append([(group, float(v)) for v in density_normalized])
    mean_t = float(mean_by_group[group])
    all_colors.append(ramp_color(SEQ_FIELDS, (mean_t - min_t) / (max_t - min_t)))
    all_groups.append(group)
    all_means.append(round(mean_t, 1))

source = ColumnDataSource(
    data={
        "xs": all_xs,
        "ys": all_ys,
        "xs_line": all_xs_line,
        "ys_line": all_ys_line,
        "color": all_colors,
        "group": all_groups,
        "mean_temp": all_means,
    }
)

# Plot (3200 x 1800 px — canonical anyplot landscape canvas)
# min_border_right reserves room for the temperature ColorBar on the right edge.
p = figure(
    width=3200,
    height=1800,
    title="ridgeline-basic · python · bokeh · anyplot.ai",
    x_axis_label=TEMPERATURE,
    y_axis_label=MONTH,
    y_range=FactorRange(factors=groups[::-1], range_padding=0.2),
    toolbar_location=None,  # bokeh's default toolbar shrinks the saved PNG below `height=`
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=260,
)

# Fill has no outline of its own — the outline is drawn separately below,
# following only the ridge curve, so the flat zero-baseline under empty
# regions stays clutter-free instead of drawing a full-width stroke.
patches_renderer = p.patches("xs", "ys", fill_color="color", fill_alpha=0.85, line_color=None, source=source)
p.multi_line("xs_line", "ys_line", line_color=INK_SOFT, line_width=1.5, source=source)

# HoverTool — distinctive Bokeh interactivity
hover = HoverTool(renderers=[patches_renderer], tooltips=[(MONTH, "@group"), ("Mean temp", "@mean_temp °C")])
p.add_tools(hover)

# ColorBar: makes the temperature-to-color encoding explicit
color_mapper = LinearColorMapper(palette=SEQ256, low=min_t, high=max_t)
color_bar = ColorBar(
    color_mapper=color_mapper,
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

# Grid
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.xgrid.grid_line_dash = "solid"
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.05

# Remove tick marks on both axes (keep tick labels) for consistent minimalism
p.xaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Set x-axis range to the padded data support (see x_grid above)
p.x_range.start = float(x_grid[0])
p.x_range.end = float(x_grid[-1])

# Background — remove four-sided outline box for cleaner L-frame look
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save — write the interactive HTML, then screenshot it with headless Chrome.
# `bokeh.io.export_png` is avoided: it probes a chromedriver binary that isn't
# reliably available in the render environment.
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
# Pin the viewport exactly via CDP — headless Chrome's --window-size sets the
# OUTER window, which still reserves a phantom title-bar height even headless.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
