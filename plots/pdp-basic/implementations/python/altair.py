""" anyplot.ai
pdp-basic: Partial Dependence Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 82/100 | Updated: 2026-12-18
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.datasets import make_regression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import partial_dependence


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

# Column constants
FEATURE = "Temperature (standardized units)"  # role: feature_values
PARTIAL_DEP = "Partial dependence (predicted energy demand, kWh)"  # role: partial_dependence
CI_LOWER = "95% CI lower"  # role: ci_lower
CI_UPPER = "95% CI upper"  # role: ci_upper

# Data: replace this block with your own table, one row per grid value
np.random.seed(42)
X, y = make_regression(n_samples=500, n_features=5, noise=10, random_state=42)
y = y + 120  # base load in kWh, so every predicted demand is positive
model = GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42)
model.fit(X, y)

# Partial dependence of the first feature (Temperature) on an 80-point grid
pd_result = partial_dependence(model, X, features=[0], grid_resolution=80, kind="average", method="brute")

# Bootstrap the training rows for a 95% band
bootstrap_pds = []
for _ in range(50):
    indices = np.random.choice(len(X), size=len(X), replace=True)
    pd_boot = partial_dependence(model, X[indices], features=[0], grid_resolution=80, kind="average", method="brute")
    bootstrap_pds.append(pd_boot["average"][0])
bootstrap_pds = np.array(bootstrap_pds)

df = pd.DataFrame(
    {
        FEATURE: pd_result["grid_values"][0],
        PARTIAL_DEP: pd_result["average"][0],
        CI_LOWER: np.percentile(bootstrap_pds, 2.5, axis=0),
        CI_UPPER: np.percentile(bootstrap_pds, 97.5, axis=0),
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
F, P, LO, HI = (c.translate(ESCAPE) for c in (FEATURE, PARTIAL_DEP, CI_LOWER, CI_UPPER))

x_enc = alt.X(
    F, type="quantitative", title=FEATURE, scale=alt.Scale(domain=[df[FEATURE].min(), df[FEATURE].max()], nice=False)
)

y_scale = alt.Scale(zero=False)

band = (
    alt.Chart(df)
    .mark_area(opacity=0.2, color=BRAND)
    .encode(x=x_enc, y=alt.Y(LO, type="quantitative", title=PARTIAL_DEP, scale=y_scale), y2=alt.Y2(HI))
)

line = (
    alt.Chart(df)
    .mark_line(strokeWidth=3, color=BRAND)
    .encode(
        x=x_enc,
        y=alt.Y(P, type="quantitative", title=PARTIAL_DEP, scale=y_scale),
        tooltip=[
            alt.Tooltip(F, type="quantitative", title=FEATURE, format=".2f"),
            alt.Tooltip(P, type="quantitative", title=PARTIAL_DEP, format=".2f"),
        ],
    )
)

chart = (
    alt.layer(band, line)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(text="pdp-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axisX(grid=False)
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
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) to the 3200 x 1800 canvas
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
w, h = img.size
if w > TW or h > TH:
    raise SystemExit(f"altair produced {w}x{h}, exceeds target {TW}x{TH}; shrink width/height")
if (w, h) != (TW, TH):
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - w) // 2, (TH - h) // 2))
    canvas.save(f"plot-{THEME}.png")
