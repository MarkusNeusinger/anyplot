"""anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

# Remove the script's own directory from sys.path so the installed altair
# package is found instead of this file (altair.py shadows the package otherwise)
import os as _os
import sys as _sys


_here = _os.path.dirname(_os.path.abspath(__file__))
_sys.path = [p for p in _sys.path if p and _os.path.abspath(p) != _here]
del _here, _os, _sys

import os
from math import comb

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / acceptable quality threshold
REJECT_RED = IMPRINT_PALETTE[4]  # semantic: rejection / consumer risk

# Constants
AQL = 0.02  # acceptable quality level
LTPD = 0.10  # lot tolerance percent defective


def accept_prob(p, n, c):
    """Binomial CDF: probability of at most c defectives in a sample of n at fraction defective p."""
    return sum(comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(c + 1))


FRACTION_DEFECTIVE = "Fraction Defective (p)"  # role: fraction_defective
PROBABILITY_ACCEPTANCE = "Probability of Acceptance P(a)"  # role: probability_acceptance
SAMPLE_PLAN = "Sampling Plan"  # role: sample_plan

# Data: binomial OC curves for three acceptance sampling plans
plans = [(50, 1), (100, 3), (200, 2)]
p_grid = np.linspace(0, 0.15, 151)
df = pd.concat(
    [
        pd.DataFrame(
            {
                FRACTION_DEFECTIVE: p_grid,
                PROBABILITY_ACCEPTANCE: accept_prob(p_grid, n, c),
                SAMPLE_PLAN: f"n={n}, c={c}",
            }
        )
        for n, c in plans
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD = FRACTION_DEFECTIVE.translate(ESCAPE)
Y_FIELD = PROBABILITY_ACCEPTANCE.translate(ESCAPE)
PLAN_FIELD = SAMPLE_PLAN.translate(ESCAPE)

plan_order = list(df[SAMPLE_PLAN].unique())
x_max = float(df[FRACTION_DEFECTIVE].max())
y_top = 1.05
label_y = 1.02

# Risk points sit on the moderate (middle) plan, read off its curve at AQL and LTPD
risk_idx = min(1, len(plan_order) - 1)
risk_plan = plan_order[risk_idx]
risk_curve = df[df[SAMPLE_PLAN] == risk_plan]
pa_at_aql = float(np.interp(AQL, risk_curve[FRACTION_DEFECTIVE], risk_curve[PROBABILITY_ACCEPTANCE]))
pa_at_ltpd = float(np.interp(LTPD, risk_curve[FRACTION_DEFECTIVE], risk_curve[PROBABILITY_ACCEPTANCE]))
alpha_text = f"α={1 - pa_at_aql:.1%} Producer risk ({risk_plan})"
beta_text = f"β={pa_at_ltpd:.1%} Consumer risk ({risk_plan})"
risk = pd.DataFrame({"x": [AQL, LTPD], "y": [pa_at_aql, pa_at_ltpd], "risk": [alpha_text, beta_text]})
# Consumer label sits in the free band above the tail curves; a thin leader joins it to its point
beta_label_x = LTPD + 0.03 * x_max
beta_label_y = 0.055
leader = pd.DataFrame({"x": [LTPD], "y": [pa_at_ltpd], "x2": [beta_label_x], "y2": [beta_label_y - 0.005]})

color_scale = alt.Scale(domain=plan_order, range=IMPRINT_PALETTE[: len(plan_order)])
dash_scale = alt.Scale(domain=plan_order, range=[[1, 0], [8, 4], [2, 2]])
risk_color = IMPRINT_PALETTE[risk_idx]  # the annotated plan's color

nearest = alt.selection_point(nearest=True, on="pointerover", fields=[X_FIELD], empty=False)

base_x = alt.X(
    X_FIELD,
    type="quantitative",
    title=FRACTION_DEFECTIVE,
    scale=alt.Scale(domain=[0, x_max], nice=False),
    axis=alt.Axis(format=".0%", tickCount=8),
)
base_y = alt.Y(
    Y_FIELD,
    type="quantitative",
    title=PROBABILITY_ACCEPTANCE,
    scale=alt.Scale(domain=[0, y_top]),
    axis=alt.Axis(values=np.arange(0, 1.01, 0.1).round(1).tolist()),
)

# OC curves: color + dash redundancy
oc_lines = (
    alt.Chart(df)
    .mark_line(strokeWidth=2.5)
    .encode(
        x=base_x,
        y=base_y,
        color=alt.Color(
            PLAN_FIELD,
            type="nominal",
            title=SAMPLE_PLAN,
            scale=color_scale,
            sort=plan_order,
            legend=alt.Legend(
                titleFontSize=10,
                titleFontWeight="bold",
                titleColor=INK,
                labelFontSize=10,
                labelColor=INK_SOFT,
                symbolStrokeWidth=2.5,
                symbolSize=150,
                symbolType="stroke",
                symbolOpacity=1,
                orient="top-right",
                offset=8,
                padding=8,
                cornerRadius=6,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                direction="vertical",
            ),
        ),
        strokeDash=alt.StrokeDash(PLAN_FIELD, type="nominal", scale=dash_scale, sort=plan_order, legend=None),
    )
)

# Hover interaction
select_layer = (
    alt.Chart(df)
    .mark_point(size=300, opacity=0)
    .encode(
        x=alt.X(X_FIELD, type="quantitative"),
        y=alt.Y(Y_FIELD, type="quantitative"),
        color=alt.Color(PLAN_FIELD, type="nominal", scale=color_scale, legend=None),
        tooltip=[
            alt.Tooltip(PLAN_FIELD, type="nominal", title="Plan"),
            alt.Tooltip(X_FIELD, type="quantitative", title="Fraction Defective", format=".3f"),
            alt.Tooltip(Y_FIELD, type="quantitative", title="P(Accept)", format=".3f"),
        ],
    )
    .add_params(nearest)
)
hover_rule = (
    alt.Chart(df)
    .mark_rule(strokeWidth=1, color=INK_SOFT, strokeDash=[3, 3], opacity=0.5)
    .encode(x=alt.X(X_FIELD, type="quantitative"))
    .transform_filter(nearest)
)
hover_points = (
    alt.Chart(df)
    .mark_point(filled=True, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=alt.X(X_FIELD, type="quantitative"),
        y=alt.Y(Y_FIELD, type="quantitative"),
        color=alt.Color(PLAN_FIELD, type="nominal", scale=color_scale, legend=None),
        size=alt.condition(nearest, alt.value(200), alt.value(0)),
        tooltip=[
            alt.Tooltip(PLAN_FIELD, type="nominal", title="Plan"),
            alt.Tooltip(X_FIELD, type="quantitative", title="Fraction Defective", format=".3f"),
            alt.Tooltip(Y_FIELD, type="quantitative", title="P(Accept)", format=".3f"),
        ],
    )
)

# AQL / LTPD reference lines with labels
refs = pd.DataFrame(
    {
        "x": [AQL, LTPD],
        "y0": 0.0,
        "y": 1.0,
        "ty": label_y,
        "text": ["AQL", "LTPD"],
        "color": [ANYPLOT_AMBER, REJECT_RED],
    }
)
ref_layers = [
    layer
    for _, r in refs.iterrows()
    for layer in (
        alt.Chart(refs.loc[[_]])
        .mark_rule(strokeDash=[6, 4], strokeWidth=1.5, opacity=0.9, color=r["color"])
        .encode(x=alt.X("x:Q"), y=alt.Y("y0:Q"), y2="y:Q"),
        alt.Chart(refs.loc[[_]])
        .mark_text(fontSize=11, fontWeight="bold", dy=-4, color=INK)
        .encode(x=alt.X("x:Q"), y=alt.Y("ty:Q"), text="text:N"),
    )
]

# Risk annotation points and labels
risk_points = (
    alt.Chart(risk)
    .mark_point(filled=True, size=200, stroke=PAGE_BG, strokeWidth=2, color=risk_color)
    .encode(
        x=alt.X("x:Q"),
        y=alt.Y("y:Q"),
        tooltip=[alt.Tooltip("risk:N", title="Risk"), alt.Tooltip("y:Q", title="P(Accept)", format=".3f")],
    )
)
alpha_label = (
    alt.Chart(risk.iloc[:1])
    .mark_text(fontSize=12, fontWeight="bold", align="left", baseline="middle", dx=12, dy=-10, color=INK)
    .encode(x=alt.X("x:Q"), y=alt.Y("y:Q"), text="risk:N")
)
beta_leader = (
    alt.Chart(leader)
    .mark_rule(strokeWidth=1, color=INK_SOFT)
    .encode(x=alt.X("x:Q"), y=alt.Y("y:Q"), x2="x2:Q", y2="y2:Q")
)
beta_label = (
    alt.Chart(pd.DataFrame({"x": [beta_label_x], "y": [beta_label_y], "risk": [beta_text]}))
    .mark_text(fontSize=12, fontWeight="bold", align="left", baseline="bottom", color=INK)
    .encode(x=alt.X("x:Q"), y=alt.Y("y:Q"), text="risk:N")
)

# Shaded risk zones (subtle)
zones = pd.DataFrame({"x": [0, LTPD], "x2": [AQL, x_max], "y": 0, "y2": y_top, "color": [ANYPLOT_AMBER, REJECT_RED]})
zone_layers = [
    alt.Chart(zones.loc[[_]])
    .mark_rect(opacity=0.05, color=r["color"])
    .encode(x=alt.X("x:Q"), x2="x2:Q", y=alt.Y("y:Q"), y2="y2:Q")
    for _, r in zones.iterrows()
]

chart = (
    alt.layer(
        *zone_layers,
        *ref_layers,
        oc_lines,
        hover_points,
        beta_leader,
        risk_points,
        alpha_label,
        beta_label,
        select_layer,
        hover_rule,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "curve-oc · python · altair · anyplot.ai",
            subtitle="Acceptance Sampling Plans — Producer’s & Consumer’s Risk",
            fontSize=16,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            color=INK,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        gridOpacity=0.15,
        gridColor=INK,
        domainWidth=0,
        tickSize=0,
    )
    .configure_legend(titlePadding=6, labelLimit=300)
    .configure_title(color=INK)
)

# Save: PNG at 4x, then pad to the exact canvas (never crop)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
