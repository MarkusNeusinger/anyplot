"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: altair 6.2.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import sys


# Remove script directory from sys.path to avoid importing local altair.py instead of the package
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)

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

# Imprint palette: observed data takes position 1, the fitted model position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TIME = "Orbital Phase"  # role: time
PERIOD = "Orbital Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux Uncertainty"  # role: flux_err
MODEL_FLUX = "Model Flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
# `time` is already folded to orbital phase 0.0-1.0, so the period column only documents the fold.
np.random.seed(42)
n_points = 500
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))

# Smooth transit model: tanh ingress/egress with quadratic limb darkening
transit_center, transit_width, transit_depth = 0.5, 0.025, 0.01
limb_u1, limb_u2, sharpness = 0.4, 0.2, 120
dist = np.abs(phase - transit_center)
box = 0.5 * (np.tanh(sharpness * (transit_width - dist)) + 1.0)
mu = np.clip(1.0 - (dist / transit_width) ** 2, 0, 1)
limb = 1.0 - limb_u1 * (1 - mu) - limb_u2 * (1 - mu) ** 2
model_flux = 1.0 - transit_depth * box * limb

# Observed flux with Gaussian noise
flux_err = np.random.uniform(0.0008, 0.0018, n_points)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err

df = pd.DataFrame({TIME: phase, PERIOD: 3.52, FLUX: flux, FLUX_ERR: flux_err, MODEL_FLUX: model_flux})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
LOWER, UPPER = "lower", "upper"
OBSERVED, MODEL = "Observed Data", "Transit Model"

obs = df.sort_values(TIME)
obs[LOWER] = obs[FLUX] - obs[FLUX_ERR]
obs[UPPER] = obs[FLUX] + obs[FLUX_ERR]
pad = 0.05 * (obs[UPPER].max() - obs[LOWER].min())
y_scale = alt.Scale(domain=[obs[LOWER].min() - pad, obs[UPPER].max() + pad], nice=False)
x_axis = alt.Axis(grid=True, gridOpacity=0.12, tickCount=10)
y_axis = alt.Axis(grid=True, gridOpacity=0.15, format=".3f", tickCount=6)

x_enc = alt.X(TIME.translate(ESCAPE), type="quantitative", title=TIME, axis=x_axis)
y_enc = alt.Y(FLUX.translate(ESCAPE), type="quantitative", title=FLUX, scale=y_scale, axis=y_axis)

# Error bars: one rule per observation, lighter than the points
error_bars = (
    alt.Chart(obs)
    .mark_rule(strokeWidth=1, opacity=0.6, color=IMPRINT_PALETTE[0])
    .encode(x=x_enc, y=alt.Y(LOWER, type="quantitative", scale=y_scale, title=FLUX), y2=alt.Y2(UPPER))
)

points = (
    alt.Chart(obs)
    .mark_circle(size=30, opacity=0.5)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.value(IMPRINT_PALETTE[0]),
        tooltip=[
            alt.Tooltip(TIME.translate(ESCAPE), type="quantitative", title="Phase", format=".4f"),
            alt.Tooltip(FLUX.translate(ESCAPE), type="quantitative", title="Flux", format=".5f"),
            alt.Tooltip(FLUX_ERR.translate(ESCAPE), type="quantitative", title="Error", format=".5f"),
        ],
    )
)

# Model curve: the model flux of every row, smoothed between the rows
model_line = (
    alt.Chart(obs)
    .mark_line(strokeWidth=2.5, opacity=0.9, interpolate="monotone")
    .encode(
        x=alt.X(TIME.translate(ESCAPE), type="quantitative", title=TIME),
        y=alt.Y(MODEL_FLUX.translate(ESCAPE), type="quantitative", scale=y_scale, title=FLUX),
        color=alt.value(IMPRINT_PALETTE[1]),
    )
)

# Invisible points drive one legend entry per series
legend_df = pd.DataFrame({TIME: [obs[TIME].iloc[0]] * 2, FLUX: [obs[FLUX].iloc[0]] * 2, "series": [OBSERVED, MODEL]})
legend_points = (
    alt.Chart(legend_df)
    .mark_point(size=0, filled=True, opacity=0)
    .encode(
        x=alt.X(TIME.translate(ESCAPE), type="quantitative", title=TIME),
        y=alt.Y(FLUX.translate(ESCAPE), type="quantitative", scale=y_scale, title=FLUX),
        color=alt.Color(
            "series",
            type="nominal",
            scale=alt.Scale(domain=[OBSERVED, MODEL], range=IMPRINT_PALETTE[:2]),
            legend=alt.Legend(
                title=None,
                orient="top-right",
                labelFontSize=10,
                symbolSize=80,
                padding=10,
                cornerRadius=4,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                labelColor=INK_SOFT,
            ),
        ),
    )
)

# Interactive hover: nearest observation with a crosshair
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[TIME], empty=False)
hover_x = alt.X(TIME.translate(ESCAPE), type="quantitative", title=TIME)
hover_y = alt.Y(FLUX.translate(ESCAPE), type="quantitative", scale=y_scale, title=FLUX)

selectors = alt.Chart(obs).mark_point(size=1, opacity=0).encode(x=hover_x, y=hover_y).add_params(nearest)
hover_rule = (
    alt.Chart(obs)
    .mark_rule(color=INK_SOFT, strokeWidth=1, strokeDash=[3, 3])
    .encode(x=hover_x)
    .transform_filter(nearest)
)
hover_point = (
    alt.Chart(obs)
    .mark_circle(size=120, color=IMPRINT_PALETTE[0], stroke=IMPRINT_PALETTE[0], strokeWidth=2, opacity=1)
    .encode(x=hover_x, y=hover_y)
    .transform_filter(nearest)
)

TITLE = "lightcurve-transit · python · altair · anyplot.ai"

chart = (
    alt.layer(error_bars, points, model_line, legend_points, selectors, hover_rule, hover_point)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            TITLE,
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle="Phase-folded Kepler photometry with limb-darkened transit model",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
            anchor="start",
            offset=8,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

# Save: landscape 3200 x 1800 (800 x 450 at scale_factor 4)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
