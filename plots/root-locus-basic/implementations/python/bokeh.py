""" anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

# Remove the script's own directory from sys.path so that `import bokeh` resolves
# to the installed package rather than this file (which shares the name "bokeh.py").
import os as _os
import sys as _sys


_here = _os.path.dirname(_os.path.abspath(__file__))
_sys.path = [p for p in _sys.path if not p or _os.path.abspath(p) != _here]
del _sys, _os, _here

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
REAL_COLOR = IMPRINT_PALETTE[0]  # branch that stays on the real axis
COMPLEX_COLOR = IMPRINT_PALETTE[1]  # conjugate pair of complex branches
STABILITY_COLOR = IMPRINT_PALETTE[4]  # semantic: stability boundary (danger)

# Constants
DAMPING_RATIOS = [0.2, 0.4, 0.6, 0.8]  # constant-damping guide rays
NATURAL_FREQUENCIES = [1, 2, 3, 4]  # constant-ωn guide arcs
COMPLEX_TOL = 1e-3  # an imaginary part above this makes a branch complex

# Columns: set these to your table's column names
REAL = "Real Axis (σ)"  # role: real
IMAG = "Imaginary Axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch

# Data: replace this block with your own table, for example df = pd.read_csv("locus.csv")
# Closed-loop poles of G(s) = 1 / (s(s+1)(s+3)) under unity feedback: s³ + 4s² + 3s + K = 0
open_loop_denominator = [1, 4, 3, 0]
# Breakaway point: a real stationary point of K(s) between the two poles nearest the origin
stationary = np.roots(np.polyder(open_loop_denominator))
breakaway_s = max(s.real for s in stationary if abs(s.imag) < 1e-9 and s.real < 0)
breakaway_k = -np.polyval(open_loop_denominator, breakaway_s)  # a sample, so both branches share the point
gains = np.unique(
    np.concatenate(
        [
            np.linspace(0, 0.5, 200),
            np.linspace(0.5, 5, 600),
            np.linspace(5, 20, 600),
            np.linspace(20, 30, 400),
            np.linspace(breakaway_k - 0.05, breakaway_k + 0.05, 201),  # dense around the split
            [breakaway_k],
        ]
    )
)
roots = np.array([np.sort_complex(np.roots(open_loop_denominator[:-1] + [k])) for k in gains])
df = pd.DataFrame(
    {
        REAL: roots.real.T.ravel(),
        IMAG: roots.imag.T.ravel(),
        GAIN: np.tile(gains, roots.shape[1]),
        BRANCH: np.repeat([f"Branch {b + 1}" for b in range(roots.shape[1])], len(gains)),
    }
)

# Plot: reads only df and the constants above
branches = {name: rows.sort_values(GAIN) for name, rows in df.groupby(BRANCH, sort=False)}

# Open-loop poles are the closed-loop poles at the lowest gain
poles = df[df[GAIN] == df[GAIN].min()]
poles = poles[poles[IMAG].abs() < COMPLEX_TOL].drop_duplicates(subset=REAL)

# Real-axis locus: segments left of an odd number of real poles
edges = sorted(poles[REAL], reverse=True) + [df[REAL].min()]
real_segments = [(edges[i], edges[i + 1]) for i in range(0, len(edges) - 1, 2)]

# Imaginary-axis crossings: interpolate where a branch's real part changes sign
crossings = []
for rows in branches.values():
    re, im, k = rows[REAL].to_numpy(), rows[IMAG].to_numpy(), rows[GAIN].to_numpy()
    for i in np.flatnonzero(re[:-1] * re[1:] < 0):
        t = re[i] / (re[i] - re[i + 1])
        crossings.append((0.0, im[i] + t * (im[i + 1] - im[i]), k[i] + t * (k[i + 1] - k[i])))
crossings = pd.DataFrame(crossings, columns=[REAL, IMAG, GAIN])

# Plot frame in px (canvas 3200x1800 minus the border reservations); equal data units per px
FRAME_W, FRAME_H = 2970, 1530
x_lo = df[REAL].min() * 1.05
y_hi = df[IMAG].abs().max() * 1.15

title = "root-locus-basic · python · bokeh · anyplot.ai"
title_fontsize = f"{round(50 * 67 / len(title))}pt" if len(title) > 67 else "50pt"

p = figure(
    frame_width=FRAME_W,
    frame_height=FRAME_H,
    title=title,
    x_axis_label=REAL,
    y_axis_label=IMAG,
    x_range=Range1d(x_lo, x_lo + 2 * y_hi * FRAME_W / FRAME_H),
    y_range=Range1d(-y_hi, y_hi),
    match_aspect=True,
    toolbar_location=None,  # prevents toolbar adding ~30-50px above canvas in PNG
    min_border_bottom=160,  # room for 34pt x-tick labels + 42pt x-axis label
    min_border_left=180,  # room for 34pt y-tick labels + 42pt y-axis label
    min_border_top=110,  # room for 50pt title
    min_border_right=50,
)

# Constant-damping rays, each ending where it leaves the view; its label sits at that end
for zeta in DAMPING_RATIOS:
    sin_t = np.sqrt(1 - zeta**2)
    r_end = min(abs(x_lo), y_hi / sin_t)
    x_end, y_end = -r_end * zeta, r_end * sin_t
    for sign in (1, -1):
        p.line(
            x=[0, x_end], y=[0, sign * y_end], line_color=INK_MUTED, line_width=1.5, line_alpha=0.5, line_dash="dotted"
        )
    p.add_layout(
        Label(
            x=x_end,
            y=y_end,
            text=f"ζ={zeta}",
            text_font_size="28pt",
            text_color=INK_MUTED,
            text_baseline="top",
            y_offset=-4,
        )
    )

# Constant natural-frequency arcs, labelled on the upper arc at 135°
theta = np.linspace(np.pi / 2, np.pi, 60)
for wn in [w for w in NATURAL_FREQUENCIES if w * np.sin(np.radians(135)) < y_hi * 0.9]:
    for sign in (1, -1):
        p.line(
            x=(wn * np.cos(theta)).tolist(),
            y=(sign * wn * np.sin(theta)).tolist(),
            line_color=INK_MUTED,
            line_width=1.5,
            line_alpha=0.45,
            line_dash="dotted",
        )
    p.add_layout(
        Label(
            x=wn * np.cos(np.radians(135)),
            y=wn * np.sin(np.radians(135)),
            text=f"ωn={wn}",
            text_font_size="28pt",
            text_color=INK_MUTED,
            text_align="right",
            x_offset=-8,
        )
    )

# Real-axis locus segments, under the branches so the breakaway split stays visible
for x0, x1 in real_segments:
    p.segment(
        x0=[x0],
        y0=[0],
        x1=[x1],
        y1=[0],
        line_color=REAL_COLOR,
        line_width=10,
        line_alpha=0.55,
        legend_label="Real-axis locus",
    )

# Locus branches: the ones that stay real take the brand color, complex ones share the second position
hover_targets = []
for rows in branches.values():
    is_complex = rows[IMAG].abs().max() > COMPLEX_TOL
    hover_targets.append(
        p.line(
            x=REAL,
            y=IMAG,
            source=ColumnDataSource(rows),
            line_width=10,
            line_cap="round",
            line_join="round",
            color=COMPLEX_COLOR if is_complex else REAL_COLOR,
            legend_label="Complex branches" if is_complex else "Real-axis locus",
        )
    )

    # Direction arrow for increasing gain, two thirds along the branch
    j = len(rows) * 2 // 3
    dx = rows[REAL].iloc[j + 20] - rows[REAL].iloc[j]
    dy = rows[IMAG].iloc[j + 20] - rows[IMAG].iloc[j]
    p.scatter(
        x=[rows[REAL].iloc[j]],
        y=[rows[IMAG].iloc[j]],
        size=28,
        marker="triangle",
        color=COMPLEX_COLOR if is_complex else REAL_COLOR,
        angle=[np.arctan2(dy, dx) - np.pi / 2],
        alpha=0.9,
    )

# Open-loop poles (× markers)
p.scatter(
    x=REAL,
    y=IMAG,
    source=ColumnDataSource(poles),
    size=45,
    marker="x",
    color=INK,
    line_width=5,
    legend_label="Open-loop poles",
)

# Imaginary-axis crossings: the stability boundary
p.scatter(
    x=REAL,
    y=IMAG,
    source=ColumnDataSource(crossings),
    size=35,
    marker="diamond",
    color=STABILITY_COLOR,
    line_color=PAGE_BG,
    line_width=3,
    legend_label="Imaginary-axis crossing",
)
p.add_layout(
    Span(
        location=0, dimension="height", line_color=STABILITY_COLOR, line_width=2.5, line_alpha=0.25, line_dash="dashed"
    )
)
if len(crossings):
    top = crossings.loc[crossings[IMAG].idxmax()]
    p.add_layout(
        Label(
            x=top[REAL],
            y=top[IMAG],
            text=f"K={top[GAIN]:.0f}, ω={top[IMAG]:.2f}",
            text_font_size="26pt",
            text_color=STABILITY_COLOR,
            text_font_style="bold",
            x_offset=-30,
            y_offset=20,
            text_align="right",
        )
    )

# HoverTool (active in HTML preview)
p.add_tools(
    HoverTool(
        renderers=hover_targets,
        tooltips=(
            f'<div style="font-size:30px; line-height:1.35; padding:6px 10px; color:{INK}; background:{ELEVATED_BG}">'
            f"<b>@{{{BRANCH}}}</b><br>Real part: @{{{REAL}}}{{0.000}}<br>Imaginary part: @{{{IMAG}}}{{0.000}}"
            f"<br>{GAIN}: @{{{GAIN}}}{{0.000}}</div>"
        ),
        point_policy="snap_to_data",
        line_policy="nearest",
        mode="mouse",
    )
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_font_size = title_fontsize
p.title.text_color = INK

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
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12
p.xgrid.grid_line_width = 1.0
p.ygrid.grid_line_width = 1.0

p.xaxis.ticker.desired_num_ticks = 10
p.yaxis.ticker.desired_num_ticks = 10

p.legend.location = "top_right"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_alpha = 0.92
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.border_line_width = 2
p.legend.glyph_width = 72
p.legend.glyph_height = 72
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 20

# Save HTML (interactive catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome, viewport pinned to the canvas via CDP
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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
