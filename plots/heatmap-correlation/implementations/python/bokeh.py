"""anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, HoverTool, LabelSet, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants
CORRELATION = "Correlation"  # label of the color bar
VARIABLE_AXIS = "Economic Indicators"  # title of both axes
N_HIGHLIGHT = 2  # strongest off-diagonal relationships to outline

# Columns: set these to your table's column names, one per variable
VARIABLES = [
    "GDP",
    "Unemployment",
    "Inflation",
    "Interest Rate",
    "Stock Index",
    "Consumer Conf.",
    "Housing",
    "Exports",
]  # role: variable_

# Data: replace this block with your own table of observations, for example df = pd.read_csv("indicators.csv")
# 240 quarterly observations of economic indicators, drawn so that GDP and the stock index rise together
# and unemployment moves against consumer confidence
target = np.array(
    [
        [1.00, -0.72, 0.35, 0.28, 0.85, 0.78, 0.65, 0.72],
        [-0.72, 1.00, -0.15, -0.22, -0.68, -0.82, -0.55, -0.48],
        [0.35, -0.15, 1.00, 0.65, 0.12, -0.25, -0.18, 0.22],
        [0.28, -0.22, 0.65, 1.00, -0.08, -0.35, -0.42, 0.15],
        [0.85, -0.68, 0.12, -0.08, 1.00, 0.72, 0.58, 0.62],
        [0.78, -0.82, -0.25, -0.35, 0.72, 1.00, 0.68, 0.55],
        [0.65, -0.55, -0.18, -0.42, 0.58, 0.68, 1.00, 0.45],
        [0.72, -0.48, 0.22, 0.15, 0.62, 0.55, 0.45, 1.00],
    ]
)
rng = np.random.default_rng(42)
# The hand-set target is not a valid covariance, so clip its negative eigenvalues before factoring it
eigvals, eigvecs = np.linalg.eigh(target)
factor = eigvecs * np.sqrt(np.clip(eigvals, 1e-6, None))
df = pd.DataFrame(rng.standard_normal((240, len(VARIABLES))) @ factor.T, columns=VARIABLES)

# Plot
# Pairwise Pearson correlations of the observations
corr_matrix = df[VARIABLES].corr()
variables = list(corr_matrix.columns)
corr = corr_matrix.to_numpy()

# Mask the upper triangle (above the diagonal) to avoid redundant mirrored cells
lower = np.tril(np.ones_like(corr, dtype=bool))
rows, cols = np.nonzero(lower)
values = corr[rows, cols]

# Highlight the strongest off-diagonal relationships with a bold outline
strength = np.where(rows == cols, -1.0, np.abs(values))
strongest = set(np.argsort(-strength)[:N_HIGHLIGHT])


# Imprint diverging colormap (matte-red <-> theme-adaptive midpoint <-> blue),
# built as a 256-stop ramp — see prompts/library/bokeh.md "Colors".
def _lerp_hex(c0, c1, t):
    r0, g0, b0 = (int(c0[i : i + 2], 16) for i in (1, 3, 5))
    r1, g1, b1 = (int(c1[i : i + 2], 16) for i in (1, 3, 5))
    r, g, b = (int(round(a + (b - a) * t)) for a, b in ((r0, r1), (g0, g1), (b0, b1)))
    return f"#{r:02X}{g:02X}{b:02X}"


def _luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB color."""
    lin = [
        (c / 255 / 12.92) if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4
        for c in (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _text_on(fill):
    """White or dark ink, whichever has the higher contrast against the cell fill."""
    lum = _luminance(fill)
    return "#FFFFFF" if (1.05) / (lum + 0.05) > (lum + 0.05) / (_luminance("#1A1A17") + 0.05) else "#1A1A17"


_midpoint = PAGE_BG
imprint_div = [_lerp_hex("#AE3030", _midpoint, t / 127.0) for t in range(128)] + [
    _lerp_hex(_midpoint, "#4467A3", t / 127.0) for t in range(128)
]
cell_fills = [imprint_div[min(max(round((v + 1) / 2 * 255), 0), 255)] for v in values]

# Text color follows each cell's actual fill, so the numbers keep their contrast
# at both ends of the ramp and at the theme-adaptive midpoint.
source = ColumnDataSource(
    data={
        "x": [variables[j] for j in cols],
        "y": [variables[i] for i in rows],
        "values": values,
        "text": [f"{v:.2f}" for v in values],
        "text_color": [_text_on(fill) for fill in cell_fills],
        "line_color": [INK if k in strongest else PAGE_BG for k in range(len(values))],
        "line_width": [6 if k in strongest else 2 for k in range(len(values))],
    }
)

mapper = LinearColorMapper(palette=imprint_div, low=-1, high=1)

title = "heatmap-correlation · python · bokeh · anyplot.ai"

# Square canvas — see prompts/library/bokeh.md "Canvas — hard rule, no deviation".
# `min_border_*` reserve room for the 34/42pt tick + axis-label stack so
# nothing clips at the PNG edges; `toolbar_location=None` is mandatory —
# bokeh's default toolbar adds ~30-50px above the plot that would shrink
# the saved screenshot below the target height.
p = figure(
    width=2400,
    height=2400,
    x_range=variables,
    y_range=variables[::-1],
    x_axis_location="below",
    title=title,
    toolbar_location=None,
    tools="",
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Draw rectangles for heatmap
rects = p.rect(
    x="x",
    y="y",
    width=0.95,
    height=0.95,
    source=source,
    fill_color={"field": "values", "transform": mapper},
    line_color="line_color",
    line_width="line_width",
)

# Refined hover tooltip — theme-aware card instead of the plain default table
hover = HoverTool(
    renderers=[rects],
    tooltips=f"""
    <div style="background-color:{ELEVATED_BG}; border:1px solid {INK_SOFT};
                border-radius:4px; padding:8px 10px; font-size:14px; color:{INK};">
        <div><b>@y</b> &times; <b>@x</b></div>
        <div style="color:{INK_SOFT}; margin-top:2px;">{CORRELATION}: <b>@text</b></div>
    </div>
    """,
)
p.add_tools(hover)

# Text annotations with per-cell adaptive color (see data-prep above)
labels = LabelSet(
    x="x",
    y="y",
    text="text",
    text_color="text_color",
    source=source,
    text_align="center",
    text_baseline="middle",
    text_font_size="28pt",
    text_font_style="bold",
)
p.add_layout(labels)

# Colorbar (fixed -1..1 range for consistent cross-plot interpretation)
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=11),
    label_standoff=20,
    width=60,
    location=(0, 0),
    title=CORRELATION,
    title_text_font_size="34pt",
    major_label_text_font_size="28pt",
    title_standoff=15,
)
p.add_layout(color_bar, "right")

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK

# Domain-specific axis labels
p.xaxis.axis_label = VARIABLE_AXIS
p.yaxis.axis_label = VARIABLE_AXIS
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_orientation = 0.785  # 45 degrees in radians

# Grid and axis line styling — no grid needed on a fully-tiled matrix
p.xgrid.visible = False
p.ygrid.visible = False
p.axis.axis_line_color = None
p.axis.major_tick_line_color = None

# Colorbar styling — bokeh defaults ColorBar.background_fill_color to white,
# which stays a stark white box on the dark theme unless overridden here.
color_bar.background_fill_color = PAGE_BG
color_bar.title_text_color = INK
color_bar.major_label_text_color = INK_SOFT

# Save as HTML (required catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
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
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Headless Chrome's --window-size sets the OUTER window, which still reserves
# a phantom title-bar height even headless; pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
