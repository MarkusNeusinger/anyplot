""" anyplot.ai
band-basic: Basic Band Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
BRAND = "#009E73"  # position 1: the central line
IMPRINT_BLUE = "#4467A3"  # position 3: the band fill

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: x
SIGNAL = "Oscilloscope signal (mV)"  # role: y_center
LOWER = "Lower bound, 95% CI (mV)"  # role: y_lower
UPPER = "Upper bound, 95% CI (mV)"  # role: y_upper

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
# Oscilloscope voltage with a linear drift and an uncertainty that grows over time
x = np.linspace(0, 10, 100)
center = 2 * np.sin(x) + 0.5 * x
uncertainty = 0.5 + 0.15 * x
df = pd.DataFrame({TIME: x, SIGNAL: center, LOWER: center - 1.96 * uncertainty, UPPER: center + 1.96 * uncertainty})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
time_f, signal_f, lower_f, upper_f = (c.translate(ESCAPE) for c in (TIME, SIGNAL, LOWER, UPPER))

# The y-axis title also names the band, so the PNG explains what the fill shows
Y_TITLE = f"{SIGNAL} · band: 95% CI"

# Nearest-point selection for the interactive HTML export
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[time_f], empty=False)

# Band between the two boundaries
band = (
    alt.Chart(df)
    .mark_area(opacity=0.3, color=IMPRINT_BLUE, interpolate="monotone")
    .encode(
        x=alt.X(time_f, type="quantitative", title=TIME),
        y=alt.Y(lower_f, type="quantitative", title=Y_TITLE),
        y2=alt.Y2(upper_f),
    )
)

# Central line on top of the band
line = (
    alt.Chart(df)
    .mark_line(strokeWidth=2.5, color=BRAND, interpolate="monotone")
    .encode(x=alt.X(time_f, type="quantitative"), y=alt.Y(signal_f, type="quantitative", title=Y_TITLE))
)

# Hover point with tooltip: visible in the HTML only
hover_point = (
    alt.Chart(df)
    .mark_point(color=BRAND, size=80)
    .encode(
        x=alt.X(time_f, type="quantitative"),
        y=alt.Y(signal_f, type="quantitative"),
        opacity=alt.condition(nearest, alt.value(1), alt.value(0)),
        tooltip=[
            alt.Tooltip(time_f, type="quantitative", title=TIME, format=".1f"),
            alt.Tooltip(signal_f, type="quantitative", title=SIGNAL, format=".2f"),
            alt.Tooltip(lower_f, type="quantitative", title=LOWER, format=".2f"),
            alt.Tooltip(upper_f, type="quantitative", title=UPPER, format=".2f"),
        ],
    )
    .add_params(nearest)
)

# Vertical guide rule: visible on hover in the HTML only
guide_rule = (
    alt.Chart(df)
    .mark_rule(color=INK_SOFT, strokeDash=[4, 4])
    .encode(x=alt.X(time_f, type="quantitative"), opacity=alt.condition(nearest, alt.value(0.5), alt.value(0)))
)

title = "band-basic · python · altair · anyplot.ai"
title_fs = max(11, round(16 * min(1.0, 67 / len(title))))

chart = (
    alt.layer(band, line, hover_point, guide_rule)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_fs, color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
    )
    .configure_axisX(grid=False)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
