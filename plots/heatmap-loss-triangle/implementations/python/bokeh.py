"""anyplot.ai
heatmap-loss-triangle: Actuarial Loss Development Triangle
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

# Remove this script's directory from sys.path so 'import bokeh' finds the installed package,
# not this file (bokeh.py shadows the bokeh package when run from its own directory).
import os as _os
import sys as _sys


_here = _os.path.dirname(_os.path.abspath(__file__))
_sys.path = [p for p in _sys.path if _os.path.abspath(p) != _here]

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    BasicTicker,
    ColorBar,
    ColumnDataSource,
    HoverTool,
    Legend,
    LegendItem,
    LinearColorMapper,
    NumeralTickFormatter,
    Title,
)
from bokeh.plotting import figure
from bokeh.transform import dodge, transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# The heatmap uses the Imprint sequential field ramp
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
HATCH_SCALE = 70  # tile size of the diagonal hatching on the projected (IBNR) cells: wide spacing
HATCH_WEIGHT = 2  # thin hatching lines


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(hex_color):
    """Relative luminance (0 to 1) of a hex color."""
    lin = [
        ((v / 255) / 12.92) if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4
        for v in (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
ACCIDENT_YEAR = "Accident Year"  # role: accident_year
PERIOD = "Development Period (Years)"  # role: development_period
AMOUNT = "Cumulative Claims ($K)"  # role: cumulative_amount
PROJECTED = "Projected"  # role: is_projected
FACTOR = "Age-to-Age Factor"  # role: development_factor

# Data: replace this block with your own table, for example df = pd.read_csv("triangle.csv")
np.random.seed(42)
n = 10
initial_claims = np.array([4200, 4500, 4800, 5100, 5400, 5700, 6000, 6300, 6600, 7000], dtype=float)
initial_claims += np.random.normal(0, 200, n)
dev_factors = np.array([2.50, 1.45, 1.22, 1.12, 1.07, 1.04, 1.025, 1.015, 1.008])

full_triangle = np.zeros((n, n))
for i in range(n):
    full_triangle[i, 0] = initial_claims[i]
    for j in range(1, n):
        if i + j >= n:  # projected: the cell before it times the printed factor
            link = dev_factors[j - 1]
        else:  # observed: noise on the growth beyond 1, so paid amounts never fall
            link = 1 + (dev_factors[j - 1] - 1) * np.random.normal(1.0, 0.1)
        full_triangle[i, j] = full_triangle[i, j - 1] * link

rows, cols = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
df = pd.DataFrame(
    {
        ACCIDENT_YEAR: 2015 + rows.ravel(),
        PERIOD: cols.ravel() + 1,
        AMOUNT: full_triangle.ravel(),
        PROJECTED: (rows + cols >= n).ravel(),  # upper-left triangle observed, lower-right projected
        FACTOR: np.append(dev_factors, np.nan)[cols.ravel()],
    }
)

# Plot: reads only df and the constants above
low, high = df[AMOUNT].min(), df[AMOUNT].max()
mapper = LinearColorMapper(palette=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)], low=low, high=high)

is_projected = df[PROJECTED].fillna(False).astype(bool)
cells = df.assign(
    x=df[PERIOD].astype(str),
    y=df[ACCIDENT_YEAR].astype(str),
    text=[f"{v:,.0f}" if pd.notna(v) else "" for v in df[AMOUNT]],
    status=np.where(is_projected, "Projected (IBNR)", "Actual"),
)
# Numbers and hatching take whichever of ink or page color contrasts more with the cell fill
text_colors = []
for amount in cells[AMOUNT]:
    if not math.isfinite(amount):
        text_colors.append(INK)
        continue
    fill = ramp_color(SEQ_FIELDS, (amount - low) / (high - low))
    lum = luminance(fill)
    contrast_ink = (max(lum, luminance(INK)) + 0.05) / (min(lum, luminance(INK)) + 0.05)
    contrast_page = (max(lum, luminance(PAGE_BG)) + 0.05) / (min(lum, luminance(PAGE_BG)) + 0.05)
    text_colors.append(INK if contrast_ink >= contrast_page else PAGE_BG)
cells["text_color"] = text_colors

source_actual = ColumnDataSource(cells[~is_projected])
source_proj = ColumnDataSource(cells[is_projected])
source_text = ColumnDataSource(cells)

FACTOR_ROW = "Factor"  # extra bottom row that holds the age-to-age factors

# Title length-adjusted font size (floor 34pt per bokeh library rules)
title_str = "Actuarial Loss Development Triangle · heatmap-loss-triangle · python · bokeh · anyplot.ai"
title_pt = max(34, round(50 * 67 / len(title_str))) if len(title_str) > 67 else 50

# Square canvas (2400×2400) for the symmetric grid; x-axis at top per actuarial convention
p = figure(
    width=2400,
    height=2400,
    x_range=list(cells["x"].unique()),
    y_range=[FACTOR_ROW, *reversed(cells["y"].unique())],
    title=title_str,
    x_axis_location="above",
    toolbar_location=None,
    min_border_bottom=150,
    min_border_left=200,
    min_border_top=260,
    min_border_right=130,
)

# Actual cells: solid fill, page-bg border for clean separation
r_actual = p.rect(
    x="x",
    y="y",
    width=1,
    height=1,
    source=source_actual,
    fill_color=transform(AMOUNT, mapper),
    fill_alpha=1.0,
    line_color=PAGE_BG,
    line_width=3,
)

# Projected cells: full ramp color under wide, thin diagonal hatching + dashed border to flag IBNR estimates
r_proj = p.rect(
    x="x",
    y="y",
    width=1,
    height=1,
    source=source_proj,
    fill_color=transform(AMOUNT, mapper),
    fill_alpha=1.0,
    hatch_pattern="right_diagonal_line",
    hatch_color="text_color",
    hatch_alpha=0.75,
    hatch_scale=HATCH_SCALE,
    hatch_weight=HATCH_WEIGHT,
    line_color=INK_SOFT,
    line_width=2,
    line_dash="dashed",
)

# Edge between observed and projected cells: categorical factor k spans [k, k + 1] in
# synthetic coordinates; row i (top first) spans y in [n_years - i, n_years + 1 - i] and its
# last observed column ends at x = its count of observed cells
observed_per_year = (~is_projected).groupby(df[ACCIDENT_YEAR]).sum().sort_index()
n_years = len(observed_per_year)
edge_x = [int(k) for k in observed_per_year for _ in range(2)]
edge_y = [y for i in range(n_years) for y in (n_years + 1 - i, n_years - i)]
p.line(edge_x, edge_y, line_color=INK, line_width=7, line_join="miter")

# Cell annotations
p.text(
    x="x",
    y="y",
    text="text",
    source=source_text,
    text_align="center",
    text_baseline="middle",
    text_font_size="25pt",
    text_color="text_color",
)

hover = HoverTool(
    renderers=[r_actual, r_proj],
    tooltips=[(ACCIDENT_YEAR, "@y"), (PERIOD, "@x"), ("Status", "@status"), (AMOUNT, f"$@{{{AMOUNT}}}{{0,0}}")],
)
p.add_tools(hover)

# Theme-adaptive chrome
p.title.text_font_size = f"{title_pt}pt"
p.title.text_color = INK
p.title.align = "center"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.xaxis.axis_label = PERIOD
p.yaxis.axis_label = ACCIDENT_YEAR
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.axis.axis_line_color = None
p.axis.major_tick_line_color = None
p.grid.grid_line_color = None

# Legend (below figure, horizontal)
legend = Legend(
    items=[
        LegendItem(label="Actual (Observed)", renderers=[r_actual]),
        LegendItem(label="Projected (IBNR Estimate)", renderers=[r_proj]),
    ],
    orientation="horizontal",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_width=90,
    glyph_height=60,
    border_line_color=None,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.0,
    spacing=40,
)
p.add_layout(legend, "below")

# Age-to-age development factors: one per link, in a row under the triangle,
# each centered between the two period columns it links
factors = df.groupby(PERIOD)[FACTOR].first().dropna()
factor_cells = pd.DataFrame(
    {"x": [str(int(k)) for k in factors.index], "y": FACTOR_ROW, "text": [f"{v:.3f}" for v in factors]}
)
p.text(
    x=dodge("x", 0.5, range=p.x_range),
    y="y",
    text="text",
    source=ColumnDataSource(factor_cells),
    text_align="center",
    text_baseline="middle",
    text_font_size="25pt",
    text_font_style="bold",
    text_color=INK,
)
p.add_layout(
    Title(
        text="Factor in the bottom row = growth from one period to the next",
        text_font_size="28pt",
        text_color=INK_SOFT,
        align="center",
    ),
    "below",
)

# Color bar (Imprint sequential field ramp)
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=8),
    formatter=NumeralTickFormatter(format="0,0"),
    label_standoff=14,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    title=AMOUNT,
    title_text_font_size="30pt",
    title_text_color=INK,
    width=50,
    location=(0, 0),
    background_fill_color=PAGE_BG,
    bar_line_color=None,
)
p.add_layout(color_bar, "right")

# Save interactive HTML — absolute path so the file lands in the script's directory
_impl_dir = Path(_os.path.dirname(_os.path.abspath(__file__)))
_html_path = _impl_dir / f"plot-{THEME}.html"
_png_path = _impl_dir / f"plot-{THEME}.png"

output_file(str(_html_path))
save(p)

# Screenshot with headless Chrome; the viewport is pinned exactly via CDP
W, H = 2400, 2400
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
driver.get(f"file://{_html_path.resolve()}")
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(str(_png_path))
driver.quit()
