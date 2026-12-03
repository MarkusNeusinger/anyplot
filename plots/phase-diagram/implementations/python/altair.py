""" anyplot.ai
phase-diagram: Phase Diagram (State Space Plot)
Library: altair 6.3.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per trajectory in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
EQUILIBRIUM = (0.0, 0.0)  # a damped pendulum comes to rest hanging straight down

# Columns: set these to your table's column names
ANGLE = "Angle x (rad)"  # role: x
VELOCITY = "Angular velocity dx/dt (rad/s)"  # role: dx_dt
START = "Initial condition (x, dx/dt)"  # role: extra
STEP = "Time step"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("trajectories.csv")
dt = 0.05
gamma = 0.15  # damping coefficient
n_steps = 1500  # 75 s, long enough for every spiral to wind into the rest state
initial_conditions = [(2.5, 0.0), (-2.0, 1.5), (0.5, 2.0), (1.5, -1.5)]

rows = []
for x0, v0 in initial_conditions:
    x, v = x0, v0
    label = f"({x0:.1f}, {v0:.1f})"
    for step in range(n_steps + 1):
        rows.append({ANGLE: x, VELOCITY: v, START: label, STEP: step})
        v = v + (-np.sin(x) - gamma * v) * dt
        x = x + v * dt
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FIELD_X = ANGLE.translate(ESCAPE)
FIELD_Y = VELOCITY.translate(ESCAPE)
FIELD_START = START.translate(ESCAPE)
FIELD_STEP = STEP.translate(ESCAPE)

color = alt.Color(
    FIELD_START,
    type="nominal",
    title=START,
    sort=None,
    scale=alt.Scale(range=IMPRINT_PALETTE),
    legend=alt.Legend(titleFontSize=12, labelFontSize=11, symbolStrokeWidth=3, padding=8, titlePadding=8),
)

trajectories = (
    alt.Chart(df)
    .mark_line(strokeWidth=2, opacity=0.9)
    .encode(
        x=alt.X(FIELD_X, type="quantitative", title=ANGLE, axis=alt.Axis(tickCount=8)),
        y=alt.Y(FIELD_Y, type="quantitative", title=VELOCITY, axis=alt.Axis(tickCount=8)),
        color=color,
        order=alt.Order(FIELD_STEP, type="quantitative"),
    )
)

# Filled marker where each trajectory starts
starts = (
    alt.Chart(df.groupby(START, sort=False).head(1))
    .mark_point(size=160, filled=True, opacity=1.0)
    .encode(
        x=alt.X(FIELD_X, type="quantitative"),
        y=alt.Y(FIELD_Y, type="quantitative"),
        color=alt.Color(FIELD_START, type="nominal", sort=None, scale=alt.Scale(range=IMPRINT_PALETTE), legend=None),
    )
)

# Cross at the equilibrium the spirals wind into
rest = pd.DataFrame({ANGLE: [EQUILIBRIUM[0]], VELOCITY: [EQUILIBRIUM[1]]})
equilibrium = (
    alt.Chart(rest)
    .mark_point(shape="cross", size=260, strokeWidth=2.5, color=INK)
    .encode(x=alt.X(FIELD_X, type="quantitative"), y=alt.Y(FIELD_Y, type="quantitative"))
)

chart = (
    alt.layer(trajectories, starts, equilibrium)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="phase-diagram · python · altair · anyplot.ai", fontSize=18, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=14,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save with theme suffix
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
