""" anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Updated: 2026-12-26
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FactorRange, HoverTool
from bokeh.plotting import figure
from scipy.stats import gaussian_kde
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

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
SPACING_HEIGHT = 2.4  # the tallest ridge, in row spacings; all ridges share one density scale

# Columns: set these to your table's column names
HEIGHT = "Body height of boys (cm)"  # role: value
YEAR = "School year"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("heights.csv")
rng = np.random.default_rng(42)
years = [f"Year {k}" for k in range(1, 13)]
medians = [116, 122, 128, 133, 138, 143, 149, 156, 163, 169, 173, 175]
spreads = [4.5, 4.8, 5.2, 5.6, 6.0, 6.5, 7.2, 8.2, 7.8, 6.8, 5.8, 5.5]
counts = [100, 110, 130, 150, 170, 180, 175, 170, 165, 160, 140, 130]
df = pd.DataFrame(
    {
        YEAR: np.repeat(years, counts),
        HEIGHT: np.concatenate([rng.normal(mu, sd, n) for mu, sd, n in zip(medians, spreads, counts, strict=True)]),
    }
)

# Plot: reads only df and the constants above
groups = list(df[YEAR].unique())
medians_obs = df.groupby(YEAR, sort=False)[HEIGHT].median()
low, high = medians_obs.min(), medians_obs.max()

# One density per ridge, each from its smallest to its largest value, on one shared scale
densities = {}
for group in groups:
    values = df.loc[df[YEAR] == group, HEIGHT].dropna()
    grid = np.linspace(values.min(), values.max(), 200)
    densities[group] = (grid, gaussian_kde(values, bw_method="silverman")(grid))
scale = SPACING_HEIGHT / max(d.max() for _, d in densities.values())

xs, ys, colors, hover_text = [], [], [], []
for group in groups:  # top ridge first, so each lower ridge is drawn in front of the one above
    grid, density = densities[group]
    xs.append([grid[0], *grid, grid[-1]])
    ys.append([(group, float(v)) for v in np.concatenate([[0], density * scale, [0]])])
    colors.append(ramp_color(SEQ_MARKS, (medians_obs[group] - low) / (high - low)))
    hover_text.append(f"{group}: median {medians_obs[group]:.1f} cm")

source = ColumnDataSource({"xs": xs, "ys": ys, "color": colors, "hover_text": hover_text})

# 3200 x 1800 px landscape canvas. Blank top factors leave room above the first
# ridge for its peak, so every peak stays in view.
p = figure(
    width=3200,
    height=1800,
    title="ridgeline-basic · python · bokeh · anyplot.ai",
    x_axis_label=HEIGHT,
    y_axis_label=YEAR,
    y_range=FactorRange(factors=[*groups[::-1], " ", "  "], range_padding=0),
    toolbar_location=None,  # the default toolbar would shrink the saved PNG below `height=`
    min_border_bottom=180,
    min_border_left=300,
    min_border_top=130,
    min_border_right=80,
)

patches = p.patches("xs", "ys", fill_color="color", fill_alpha=1.0, line_color=PAGE_BG, line_width=2, source=source)
p.add_tools(HoverTool(renderers=[patches], tooltips="<span style='font-size:34pt'>@hover_text</span>"))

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
pad = (df[HEIGHT].max() - df[HEIGHT].min()) * 0.03
p.x_range.start = float(df[HEIGHT].min() - pad)
p.x_range.end = float(df[HEIGHT].max() + pad)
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
