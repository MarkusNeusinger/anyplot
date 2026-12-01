""" anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import HoverTool, Label, Range1d, Span
from bokeh.plotting import ColumnDataSource, figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — regime encoding tells the route-to-chaos story.
# Semantic ordering: stable=brand green, intermediate periods cool blue/lavender,
# chaos=matte-red (Imprint semantic anchor for instability). First series #009E73.
IMPRINT_STABLE = "#009E73"  # position 1 — stable fixed point (good/safe → green)
IMPRINT_PERIOD2 = "#4467A3"  # position 3 — period-2 band
IMPRINT_PERIOD4 = "#C475FD"  # position 2 — period-4 / higher period
IMPRINT_CHAOS = "#AE3030"  # position 5 — chaotic regime (instability → red anchor)

# Constants
BIFURCATION_POINTS = [3.0, 3.449, 3.5699]  # logistic map: period-2, period-4 and the onset of chaos
REGIME_ALPHAS = [0.65, 0.50, 0.40, 0.30]  # density-aware: thicker branches opaque, the chaotic fan translucent

# Columns: set these to your table's column names
PARAMETER = "Growth Rate (r)"  # role: parameter
STATE = "Steady-State Population (x)"  # role: state

# Data: replace this block with your own table, for example df = pd.read_csv("orbits.csv")
# Logistic map x(n+1) = r * x(n) * (1 - x(n)); all r values iterate together.
n_r = 3000
n_transient = 300
n_keep = 150

r_values = np.linspace(2.5, 4.0, n_r)
x = np.full(n_r, 0.5)
for _ in range(n_transient):
    x = r_values * x * (1.0 - x)
orbit = np.empty((n_r, n_keep))
for k in range(n_keep):
    x = r_values * x * (1.0 - x)
    orbit[:, k] = x
df = pd.DataFrame({PARAMETER: np.repeat(r_values, n_keep), STATE: orbit.ravel()})

# Plot — canonical 3200×1800 landscape canvas
# Regime colour + density-aware alpha per row (np.select, no Python loop).
regime_cuts = [df[PARAMETER] < point for point in BIFURCATION_POINTS]
regime_colors = [IMPRINT_STABLE, IMPRINT_PERIOD2, IMPRINT_PERIOD4]
FILL, ALPHA = "fill", "alpha"
marks = df.copy()
marks[FILL] = np.select(regime_cuts, regime_colors, default=IMPRINT_CHAOS)
marks[ALPHA] = np.select(regime_cuts, REGIME_ALPHAS[:-1], default=REGIME_ALPHAS[-1])
source = ColumnDataSource(marks)
r_lo, r_hi = df[PARAMETER].min(), df[PARAMETER].max()
x_top = df[STATE].max()

title = "bifurcation-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=PARAMETER,
    y_axis_label=STATE,
    x_range=Range1d(r_lo - 0.02, r_hi + 0.02),
    y_range=Range1d(df[STATE].min() - 0.04, x_top + 0.04),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
    tools="pan,wheel_zoom,box_zoom,reset,save",
    active_scroll="wheel_zoom",
)

scatter = p.scatter(x=PARAMETER, y=STATE, source=source, size=2, color=FILL, alpha=ALPHA, line_color=None)

# HoverTool — Bokeh-distinctive interactive feature (live in the HTML artifact)
hover = HoverTool(
    renderers=[scatter],
    tooltips=[("r", f"@{{{PARAMETER}}}{{0.000}}"), ("x", f"@{{{STATE}}}{{0.0000}}")],
    point_policy="snap_to_data",
    mode="mouse",
)
p.add_tools(hover)

# Vertical guides at the key bifurcation points
for r_bif in BIFURCATION_POINTS:
    p.add_layout(
        Span(location=r_bif, dimension="height", line_color=INK_SOFT, line_width=2, line_alpha=0.35, line_dash="dashed")
    )

# Annotations — boxed so they read over the dense chaotic fan; heights are shares of the data maximum.
annotations = [
    (BIFURCATION_POINTS[0], 0.70 * x_top, f"r ≈ {BIFURCATION_POINTS[0]:g}\nPeriod-2", "right", -14),
    (BIFURCATION_POINTS[1], 0.90 * x_top, f"r ≈ {BIFURCATION_POINTS[1]:g}\nPeriod-4", "right", -14),
    (BIFURCATION_POINTS[2], 0.97 * x_top, f"r ≈ {BIFURCATION_POINTS[2]:.2f}\nOnset of chaos", "left", 14),
]
for r_bif, y_pos, label_text, align, offset in annotations:
    p.add_layout(
        Label(
            x=r_bif,
            y=y_pos,
            text=label_text,
            text_font_size="30pt",
            text_font_style="bold",
            text_color=INK,
            text_align=align,
            x_offset=offset,
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.82,
            border_line_color=INK_SOFT,
            border_line_alpha=0.4,
        )
    )

# Style — typography
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Chrome — clean L-frame, ticks/axis lines removed for a minimal scatter
p.xaxis.axis_line_color = None
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.xaxis.ticker.desired_num_ticks = 12
p.yaxis.ticker.desired_num_ticks = 8

# Save — interactive HTML artifact + headless-Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html", title="Bifurcation Diagram")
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
# Pin the viewport to exactly W×H (headless Chrome reserves a phantom title bar).
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme colour so the anti-aliased canvas edge shows no light line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
