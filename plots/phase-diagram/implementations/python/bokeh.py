"""anyplot.ai
phase-diagram: Phase Diagram (State Space Plot)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, FixedTicker, HoverTool, LinearColorMapper, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Imprint sequential ramp, marks stops (coloured lines sit on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Constants
EQUILIBRIUM = (0.0, 0.0)  # the damped oscillator rests at zero displacement and zero velocity

# Columns: set these to your table's column names
TRAJECTORY = "Trajectory"  # role: extra
TIME = "Time (s)"  # role: t
POSITION = "Position x (m)"  # role: x
VELOCITY = "Velocity dx/dt (m/s)"  # role: dx_dt

# Data: damped harmonic oscillator, dv/dt = -omega^2 x - gamma v, from four initial conditions.
# Replace this block with your own table, for example df = pd.read_csv("trajectories.csv")
omega, gamma, duration, n_steps = 2.0, 0.6, 14.0, 700
initial_conditions = [(2.0, 0.0), (-1.5, 2.0), (0.5, -2.5), (2.5, 1.0)]
# Exact underdamped solution: x(t) = e^(-a t) (x0 cos(wd t) + (v0 + a x0) / wd sin(wd t)), a = gamma / 2
decay = gamma / 2
omega_d = np.sqrt(omega**2 - decay**2)
t = np.linspace(0.0, duration, n_steps + 1)
frames = []
for k, (x0, v0) in enumerate(initial_conditions, start=1):
    cos_t, sin_t = np.cos(omega_d * t), np.sin(omega_d * t)
    xs = np.exp(-decay * t) * (x0 * cos_t + (v0 + decay * x0) / omega_d * sin_t)
    vs = np.exp(-decay * t) * (v0 * cos_t - (omega**2 * x0 + decay * v0) / omega_d * sin_t)
    frames.append(pd.DataFrame({TRAJECTORY: k, TIME: t, POSITION: xs, VELOCITY: vs}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
p = figure(
    width=3200,
    height=1800,
    title="phase-diagram · python · bokeh · anyplot.ai",
    x_axis_label=POSITION,
    y_axis_label=VELOCITY,
    toolbar_location=None,
    tools="",
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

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
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10
p.outline_line_color = INK_SOFT

color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=df[TIME].min(), high=df[TIME].max())

# dx/dt = 0 axis: fixed points live here
p.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_dash="dashed", line_width=3, line_alpha=0.6))

# One continuous curve per trajectory, built from short segments colored by time
lines = []
for i, (traj, rows) in enumerate(df.groupby(TRAJECTORY, sort=False)):
    segments = ColumnDataSource(
        {
            "x0": rows[POSITION].to_numpy()[:-1],
            "y0": rows[VELOCITY].to_numpy()[:-1],
            "x1": rows[POSITION].to_numpy()[1:],
            "y1": rows[VELOCITY].to_numpy()[1:],
            "t": rows[TIME].to_numpy()[:-1],
            "traj": rows[TRAJECTORY].to_numpy()[:-1],
        }
    )
    line = p.segment(
        x0="x0",
        y0="y0",
        x1="x1",
        y1="y1",
        source=segments,
        line_width=7,
        line_color={"field": "t", "transform": color_mapper},
    )
    lines.append(line)

    first = rows.iloc[0]
    p.scatter(
        x=[first[POSITION]],
        y=[first[VELOCITY]],
        size=34,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        line_color=INK,
        line_width=3,
        legend_label=f"Start {traj}: ({first[POSITION]:g}, {first[VELOCITY]:g})",
    )

# Stable equilibrium at the origin of the state space
p.scatter(
    x=[EQUILIBRIUM[0]],
    y=[EQUILIBRIUM[1]],
    size=44,
    marker="x",
    color=IMPRINT_PALETTE[4],
    line_width=8,
    legend_label="Equilibrium (stable)",
)

p.add_tools(
    HoverTool(
        renderers=lines,
        tooltips=[("Start", "@traj"), (POSITION, "@x0{0.00}"), (VELOCITY, "@y0{0.00}"), (TIME, "@t{0.0}")],
    )
)

# Color bar explains the time gradient
color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=FixedTicker(ticks=list(range(0, int(df[TIME].max()) + 1, 2))),
    title=TIME,
    title_standoff=30,
    title_text_font_size="34pt",
    title_text_color=INK,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    bar_line_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    border_line_color=None,
    width=60,
    padding=20,
    label_standoff=14,
)
p.add_layout(color_bar, "right")

p.legend.location = "top_right"
p.legend.label_text_font_size = "30pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.border_line_width = 2
p.legend.padding = 20
p.legend.spacing = 12
p.legend.glyph_height = 64
p.legend.glyph_width = 64

# Output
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
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
