"""anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import importlib
import os
import sys

import pandas as pd


# Drop script directory from sys.path so `altair` resolves the package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 (brand green) is the upside, position 5 (matte red) the downside
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
HIGH_COLOR = IMPRINT_PALETTE[0]  # semantic: green = upside gain
LOW_COLOR = IMPRINT_PALETTE[4]  # semantic: red = downside loss

# Columns: set these to your table's column names
PARAMETER = "Parameter"  # role: parameter
LOW = "Low-scenario NPV ($M)"  # role: low_value
HIGH = "High-scenario NPV ($M)"  # role: high_value
BASE = "Base-case NPV ($M)"  # role: base_value

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
# NPV sensitivity analysis for a capital investment project, one parameter varied at a time
df = pd.DataFrame(
    {
        PARAMETER: [
            "Discount Rate",
            "Revenue Growth",
            "Operating Costs",
            "Terminal Value",
            "CapEx Estimate",
            "Tax Rate",
            "Working Capital",
            "Inflation Rate",
        ],
        # Discount rate, costs, CapEx, tax, working capital and inflation lower NPV when they rise,
        # so their low-scenario result lies above the base case
        LOW: [320.0, 200.0, 305.0, 215.0, 288.0, 280.0, 272.0, 265.0],
        HIGH: [195.0, 310.0, 210.0, 295.0, 218.0, 225.0, 232.0, 238.0],
        BASE: [250.0] * 8,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
OUTPUT = "Net Present Value ($M)"
SCENARIO = "Scenario"
SCENARIO_NAMES = {LOW: "Low scenario", HIGH: "High scenario"}
title_str = "bar-tornado-sensitivity · python · altair · anyplot.ai"

base_value = df[BASE].iloc[0]
df = df.assign(span=(df[HIGH] - df[LOW]).abs())
order = df.sort_values("span", ascending=False)[PARAMETER].tolist()  # widest range at the top

# One row per bar segment, coloured by scenario
long_df = df.melt(id_vars=[PARAMETER, BASE], value_vars=[LOW, HIGH], var_name=SCENARIO, value_name=OUTPUT).replace(
    {SCENARIO: SCENARIO_NAMES}
)
p, o, s, b = (c.translate(ESCAPE) for c in (PARAMETER, OUTPUT, SCENARIO, BASE))
y_enc = alt.Y(p, type="nominal", sort=order, title=None, axis=alt.Axis(grid=False))

# Value axis with room on both sides for the end labels
pad = 0.16 * (long_df[OUTPUT].max() - long_df[OUTPUT].min())
x_domain = [long_df[OUTPUT].min() - pad, long_df[OUTPUT].max() + pad]

# Bars
bars = (
    alt.Chart(long_df)
    .mark_bar(cornerRadius=2, height=26)
    .encode(
        x=alt.X(o, type="quantitative", title=OUTPUT, scale=alt.Scale(domain=x_domain), axis=alt.Axis(grid=False)),
        x2=alt.X2(b),
        y=y_enc,
        color=alt.Color(
            s,
            type="nominal",
            title=None,
            sort=list(SCENARIO_NAMES.values()),
            scale=alt.Scale(domain=list(SCENARIO_NAMES.values()), range=[LOW_COLOR, HIGH_COLOR]),
        ),
        tooltip=[
            alt.Tooltip(p, type="nominal", title=PARAMETER),
            alt.Tooltip(s, type="nominal", title=SCENARIO),
            alt.Tooltip(o, type="quantitative", title=OUTPUT, format=",.0f"),
        ],
    )
)

# Value labels outside the bar ends, on the side of the base line each bar reaches
label_color = alt.Color(
    s, type="nominal", legend=None, scale=alt.Scale(domain=list(SCENARIO_NAMES.values()), range=[LOW_COLOR, HIGH_COLOR])
)
label_enc = {
    "x": alt.X(o, type="quantitative"),
    "y": y_enc,
    "color": label_color,
    "text": alt.Text(o, type="quantitative", format="$,.0f"),
}
left_labels = (
    alt.Chart(long_df)
    .transform_filter(alt.datum[OUTPUT.translate(ESCAPE)] < base_value)
    .mark_text(fontSize=12, fontWeight="bold", dx=-6, align="right")
    .encode(**label_enc)
)
right_labels = (
    alt.Chart(long_df)
    .transform_filter(alt.datum[OUTPUT.translate(ESCAPE)] >= base_value)
    .mark_text(fontSize=12, fontWeight="bold", dx=6, align="left")
    .encode(**label_enc)
)

# Base case reference line and its label above the top bar
rule = (
    alt.Chart(df.head(1))
    .mark_rule(strokeDash=[5, 4], strokeWidth=1.5, color=INK_SOFT)
    .encode(x=alt.X(b, type="quantitative", title=OUTPUT))
)
base_label_df = pd.DataFrame({PARAMETER: [order[0]], BASE: [base_value], "label": [f"Base: ${base_value:.0f}M"]})
base_label = (
    alt.Chart(base_label_df)
    .mark_text(align="left", dx=6, dy=-20, fontSize=12, fontWeight="bold", color=INK)
    .encode(x=alt.X(b, type="quantitative"), y=y_enc, text=alt.Text("label:N"))
)

# Interactive: hover highlights, click selects a parameter for persistent focus
highlight = alt.selection_point(on="pointerover", fields=[PARAMETER.translate(ESCAPE)], empty=False)
click = alt.selection_point(fields=[PARAMETER.translate(ESCAPE)], empty=False)
bars = bars.add_params(highlight, click).encode(
    strokeWidth=alt.condition(highlight | click, alt.value(2), alt.value(0)),
    stroke=alt.condition(highlight | click, alt.value(INK), alt.value(None)),
)

chart = (
    (bars + left_labels + right_labels + rule + base_label)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            subtitle="One-at-a-time NPV sensitivity: wider bars indicate stronger parameter influence",
            fontSize=18,
            subtitleFontSize=12,
            subtitleColor=INK_MUTED,
            anchor="start",
            color=INK,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        gridColor=INK,
        gridOpacity=0.15,
    )
    .configure_legend(
        labelFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        symbolSize=240,
        orient="bottom",
        direction="horizontal",
        titleFontSize=0,
        padding=10,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
    )
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
