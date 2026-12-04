""" anyplot.ai
campbell-basic: Campbell Diagram
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ORDERS = ["1x", "2x", "3x"]  # excitation lines at 1, 2 and 3 times the rotation speed
CRITICAL_COLOR = IMPRINT_PALETTE[4]  # resonance markers use the Imprint red

# Columns: set these to your table's column names
SPEED = "Rotational Speed (RPM)"  # role: speed
MODES = ["1st Bending", "2nd Bending", "1st Torsional", "Axial", "3rd Bending"]  # role: frequency_mode_
ENGINE_ORDER = "Engine order lines"  # role: engine_order
CRITICAL_SPEEDS = "Critical speed"  # role: critical_speeds

# Data: replace this block with your own table, for example df = pd.read_csv("rotor.csv")
# One row per speed; one column per natural-frequency mode (Hz)
speeds = np.linspace(0, 6000, 80)
base_freqs = [45, 95, 130, 175, 220]
slopes = [0.004, -0.003, 0.005, 0.001, -0.004]
curvatures = [5e-7, -4e-7, 2e-7, 1e-7, -3e-7]
columns = {SPEED: speeds}
for mode, base, slope, curv in zip(MODES, base_freqs, slopes, curvatures, strict=True):
    columns[mode] = base + slope * speeds + curv * speeds**2
df = pd.DataFrame(columns)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FREQUENCY = "Frequency (Hz)"
GROUP = "Curve"

# Engine order lines: slope = order / 60 (RPM to Hz), from the origin
for order in ORDERS:
    df[order] = int(order.rstrip("x")) * df[SPEED] / 60

# Critical speeds: where an engine order line crosses a mode curve (linear interpolation between rows)
crit_rows = []
x_all = df[SPEED].to_numpy()
for mode in MODES:
    for order in ORDERS:
        gap = (df[mode] - df[order]).to_numpy()
        for i in np.where(gap[:-1] * gap[1:] < 0)[0]:
            t = gap[i] / (gap[i] - gap[i + 1])
            crit_rows.append(
                {
                    SPEED: x_all[i] + t * (x_all[i + 1] - x_all[i]),
                    FREQUENCY: df[order].iloc[i] + t * (df[order].iloc[i + 1] - df[order].iloc[i]),
                    GROUP: f"{mode} / {order}",
                }
            )
critical = pd.DataFrame(crit_rows)

modes_long = df.melt(id_vars=SPEED, value_vars=MODES, var_name=GROUP, value_name=FREQUENCY)
orders_long = df.melt(id_vars=SPEED, value_vars=ORDERS, var_name=GROUP, value_name=FREQUENCY)
orders_long["Kind"] = ENGINE_ORDER
critical["Kind"] = CRITICAL_SPEEDS
order_ends = orders_long[orders_long[SPEED] == df[SPEED].max()]

x_scale = alt.Scale(domain=[0, df[SPEED].max() * 1.04], nice=False)
y_scale = alt.Scale(domain=[0, order_ends[FREQUENCY].max() * 1.05], nice=False)
x_enc = alt.X(SPEED.translate(ESCAPE), type="quantitative", title=SPEED, scale=x_scale)
y_enc = alt.Y(FREQUENCY.translate(ESCAPE), type="quantitative", title=FREQUENCY, scale=y_scale)

# Engine order lines: dashed grey, keyed in the legend as one entry
eo_chart = (
    alt.Chart(orders_long)
    .mark_line(strokeWidth=1.8, color=INK_MUTED, opacity=0.85)
    .encode(
        x=x_enc,
        y=y_enc,
        detail=alt.Detail(GROUP, type="nominal"),
        strokeDash=alt.StrokeDash(
            "Kind", type="nominal", title="Excitation", scale=alt.Scale(domain=[ENGINE_ORDER], range=[[8, 6]])
        ),
    )
)

# Engine order labels at the right end of each line
eo_labels = (
    alt.Chart(order_ends)
    .mark_text(fontSize=11, fontWeight="bold", align="left", dx=6, color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, text=alt.Text(GROUP, type="nominal"))
)

# Natural frequency mode curves
modes_chart = (
    alt.Chart(modes_long)
    .mark_line(strokeWidth=2.5)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            GROUP,
            type="nominal",
            title="Natural frequencies",
            sort=None,
            scale=alt.Scale(domain=MODES, range=IMPRINT_PALETTE),
        ),
    )
)

# Critical speed markers, keyed in the legend as one entry
crit_chart = (
    alt.Chart(critical)
    .mark_point(size=260, filled=True, opacity=1, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.value(CRITICAL_COLOR),
        shape=alt.Shape(
            "Kind",
            type="nominal",
            title="Resonance",
            scale=alt.Scale(domain=[CRITICAL_SPEEDS], range=["diamond"]),
            legend=alt.Legend(symbolFillColor=CRITICAL_COLOR, symbolStrokeColor=PAGE_BG),
        ),
        tooltip=[
            alt.Tooltip(GROUP, type="nominal", title="Crossing"),
            alt.Tooltip(SPEED.translate(ESCAPE), type="quantitative", title=SPEED, format=".0f"),
            alt.Tooltip(FREQUENCY.translate(ESCAPE), type="quantitative", title=FREQUENCY, format=".1f"),
        ],
    )
)

chart = (
    alt.layer(eo_chart, modes_chart, crit_chart, eo_labels)
    .resolve_scale(color="independent", shape="independent", strokeDash="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "campbell-basic · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight=500,
            anchor="start",
            color=INK,
            subtitle="Natural Frequencies vs Engine Order Excitations",
            subtitleFontSize=11,
            subtitleColor=INK_MUTED,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        gridWidth=0.5,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=10,
        symbolStrokeWidth=2.5,
        symbolSize=100,
        padding=6,
        orient="bottom",
        direction="horizontal",
        columns=5,
        labelLimit=200,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
