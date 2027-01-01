""" anyplot.ai
shap-summary: SHAP Summary Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging scale for feature values (marks): low = blue, neutral grey midpoint, high = red
DIV_MID = "#6B6A63" if THEME == "light" else "#686762"
IMPRINT_DIV = ["#4467A3", DIV_MID, "#AE3030"]

# Constants
ZERO = 0  # SHAP value where the contribution changes sign

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature_names
SHAP_VALUE = "SHAP Value (Impact on Model Output)"  # role: shap_values
FEATURE_VALUE = "Feature Value"  # role: feature_values

# Data: replace this block with your own long table, one row per sample and feature
np.random.seed(42)
n_samples = 300
feature_names = [
    "Account Age (months)",
    "Transaction Count",
    "Avg Transaction ($)",
    "Credit Score",
    "Income ($K)",
    "Debt Ratio",
    "Payment History",
    "Account Balance ($)",
    "Login Frequency",
    "Support Tickets",
]
feature_values = np.random.rand(n_samples, len(feature_names))
feature_importances = np.array([0.25, 0.20, 0.15, 0.12, 0.10, 0.07, 0.05, 0.03, 0.02, 0.01])
shap_values = np.zeros((n_samples, len(feature_names)))
for i in range(len(feature_names)):
    base_effect = (feature_values[:, i] - 0.5) * feature_importances[i] * 4
    noise = np.random.randn(n_samples) * feature_importances[i] * 0.5
    shap_values[:, i] = base_effect + noise
# Each feature's unit range (low, high, whole numbers?); the 0-1 draws are rescaled linearly into it
unit_ranges = [
    (1, 120, True),
    (5, 900, True),
    (5, 400, True),
    (300, 850, True),
    (15, 200, True),
    (0.05, 0.95, False),
    (40, 100, True),
    (0, 25000, True),
    (0, 60, True),
    (0, 12, True),
]
for i, (low, high, whole) in enumerate(unit_ranges):
    scaled = low + feature_values[:, i] * (high - low)
    feature_values[:, i] = np.round(scaled) if whole else np.round(scaled, 2)
df = pd.DataFrame(
    {
        FEATURE: np.repeat(feature_names, n_samples),
        SHAP_VALUE: shap_values.T.ravel(),
        FEATURE_VALUE: feature_values.T.ravel(),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
F, S = (c.translate(ESCAPE) for c in (FEATURE, SHAP_VALUE))
J = "jitter"  # seeded vertical position inside a row, layout only
df[J] = np.random.rand(len(df))

# Color position: each feature's values run from its own lowest (0) to its own highest (1);
# a feature with a single value sits at the midpoint, a missing value stays missing
by_feature = df.groupby(FEATURE)[FEATURE_VALUE]
span = by_feature.transform("max") - by_feature.transform("min")
df["position"] = ((df[FEATURE_VALUE] - by_feature.transform("min")) / span.where(span > 0)).fillna(0.5)
df.loc[df[FEATURE_VALUE].isna(), "position"] = np.nan

# Hover text of the value: whole numbers for a feature whose values are all whole, else two decimals
whole_feature = by_feature.transform(lambda s: bool((s.dropna() % 1 == 0).all()))
df["shown"] = np.where(
    whole_feature, df[FEATURE_VALUE].round(0).astype("Int64").astype(str), df[FEATURE_VALUE].round(2).astype(str)
)
df.loc[df[FEATURE_VALUE].isna(), "shown"] = ""

# Most important feature (largest mean |SHAP|) first
order = df.groupby(FEATURE)[SHAP_VALUE].apply(lambda s: s.abs().mean()).sort_values(ascending=False).index.tolist()

scatter = (
    alt.Chart(df)
    .mark_circle(size=14, opacity=0.75, stroke=INK_SOFT, strokeWidth=0.4)
    .encode(
        x=alt.X(S, type="quantitative", title=SHAP_VALUE, axis=alt.Axis(grid=True)),
        y=alt.Y(F, type="nominal", title=None, sort=order, axis=alt.Axis(ticks=False)),
        color=alt.Color(
            "position",
            type="quantitative",
            title=FEATURE_VALUE,
            scale=alt.Scale(range=IMPRINT_DIV, domain=[0, 1], domainMid=0.5, interpolate="rgb"),
            legend=alt.Legend(
                orient="right",
                gradientLength=160,
                gradientThickness=14,
                values=[0, 1],
                labelExpr="datum.value == 1 ? 'High' : 'Low'",
            ),
        ),
        yOffset=alt.YOffset(J, type="quantitative", scale=alt.Scale(domain=[0, 1]), title=None),
        tooltip=[
            alt.Tooltip(F, title=FEATURE),
            alt.Tooltip(S, type="quantitative", title=SHAP_VALUE, format=".3f"),
            alt.Tooltip("shown", type="nominal", title=FEATURE_VALUE),
        ],
    )
)

zero_line = (
    alt.Chart(pd.DataFrame({"x": [ZERO]}))
    .mark_rule(color=INK_SOFT, strokeWidth=1.2, strokeDash=[5, 3])
    .encode(x=alt.X("x:Q"))
)

chart = (
    (zero_line + scatter)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("shap-summary · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=6,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=11,
        labelFontSize=10,
    )
)

# Save: pad (never crop) the PNG with the page color up to the 3200 x 1800 target
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TARGET_W or img.height > TARGET_H:
    raise SystemExit(f"altair rendered {img.width}x{img.height}, larger than {TARGET_W}x{TARGET_H}; shrink the view")
canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
canvas.save(f"plot-{THEME}.png")
