""" anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — data colors stay identical across themes
BRAND = "#009E73"  # measured loop — ALWAYS first series
PREDICTED = INK_MUTED  # predicted normal overlay — theme-adaptive muted
PEF_RED = "#AE3030"  # Imprint matte red — focal Peak Expiratory Flow marker
FEV1_BLUE = "#4467A3"  # Imprint blue — FEV1 reference

# Constants
FLOW_TITLE = "Flow (L/s)"

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXPIRATORY = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSPIRATORY = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PREDICTED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PREDICTED_EXPIRATORY = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PREDICTED_INSPIRATORY = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
# One row per volume step, each limb as a function of volume (ascending).
np.random.seed(42)
n_points = 150
rise_share = 0.12  # share of the expiratory limb spent rising to the peak


def expiratory_limb(fvc, pef):
    """Sharp rise to PEF, then a roughly linear decline to zero flow at FVC."""
    vol = np.linspace(0, fvc, n_points)
    peak_idx = int(n_points * rise_share)
    rise = pef * np.linspace(0, 1, peak_idx + 1) ** 0.5  # concave: flow jumps early, rise takes ~0.12 s
    remaining = vol[peak_idx:] - vol[peak_idx]
    decline = pef * (1 - (remaining / (fvc - vol[peak_idx])) ** 0.85)
    return vol, np.concatenate([rise, decline[1:]])


vol_measured, flow_exp = expiratory_limb(4.8, 9.5)
flow_exp = flow_exp + np.random.normal(0, 0.015, n_points)  # subtle physiological noise
flow_exp = np.clip(flow_exp, 0, None)
flow_exp[[0, -1]] = 0

vol_predicted, flow_pred_exp = expiratory_limb(5.2, 10.5)

# Inspiratory limbs: symmetric U-shapes below the zero-flow line
flow_insp = -5.5 * np.sin(np.linspace(0, np.pi, n_points)) + np.random.normal(0, 0.015, n_points)
flow_insp[[0, -1]] = 0
flow_pred_insp = -6.2 * np.sin(np.linspace(0, np.pi, n_points))
flow_pred_insp[[0, -1]] = 0

df = pd.DataFrame(
    {
        VOLUME: vol_measured,
        FLOW_EXPIRATORY: flow_exp,
        FLOW_INSPIRATORY: flow_insp,
        VOLUME_PREDICTED: vol_predicted,
        FLOW_PREDICTED_EXPIRATORY: flow_pred_exp,
        FLOW_PREDICTED_INSPIRATORY: flow_pred_insp,
    }
)

# Plot
# Closed loops: the expiratory limb out to FVC, then the inspiratory limb back to zero volume
loops = []
for curve, vol_col, exp_col, insp_col in [
    ("Measured", VOLUME, FLOW_EXPIRATORY, FLOW_INSPIRATORY),
    ("Predicted", VOLUME_PREDICTED, FLOW_PREDICTED_EXPIRATORY, FLOW_PREDICTED_INSPIRATORY),
]:
    loops.append(
        pd.DataFrame(
            {
                "volume": np.concatenate([df[vol_col], df[vol_col][::-1]]),
                "flow": np.concatenate([df[exp_col], df[insp_col][::-1]]),
                "curve": curve,
            }
        )
    )
df_all = pd.concat(loops, ignore_index=True)
df_all["order"] = df_all.groupby("curve").cumcount()
df_measured = df_all[df_all["curve"] == "Measured"]

# Clinical values: FVC is the loop's width, PEF its peak, FEV1 the volume exhaled after one second
fvc = df[VOLUME].max()
step_volume = df[VOLUME].diff()
step_flow = (df[FLOW_EXPIRATORY] + df[FLOW_EXPIRATORY].shift()) / 2  # mean flow over each volume step
valid = step_volume.notna() & step_flow.gt(0)
elapsed = (step_volume[valid] / step_flow[valid]).cumsum()  # seconds since the start of the blow
fev1 = float(np.interp(1.0, elapsed, df[VOLUME][valid]))
pef_idx = df[FLOW_EXPIRATORY].idxmax()
pef_vol = df.loc[pef_idx, VOLUME]
pef_flow = df.loc[pef_idx, FLOW_EXPIRATORY]

# Axis domains: a little outside the data, so the region labels fit inside
x_max = max(df[VOLUME].max(), df[VOLUME_PREDICTED].max())
flow_hi = max(df[FLOW_EXPIRATORY].max(), df[FLOW_PREDICTED_EXPIRATORY].max())
flow_lo = min(df[FLOW_INSPIRATORY].min(), df[FLOW_PREDICTED_INSPIRATORY].min())
x_domain = [-0.06 * x_max, 1.08 * x_max]
y_domain = [flow_lo * 1.3, flow_hi * 1.14]

df_pef = pd.DataFrame({"volume": [pef_vol], "flow": [pef_flow], "label": [f"PEF = {pef_flow:.1f} L/s"]})
df_clinical = pd.DataFrame(
    {
        "volume": [0.83 * fvc],
        "flow": [0.86 * flow_hi],
        "label": [f"FVC = {fvc:.1f} L\nFEV₁ = {fev1:.1f} L\nPEF = {pef_flow:.1f} L/s"],
    }
)

# FEV1 marker: vertical reference through the measured loop at the FEV1 volume
fev1_exp = float(np.interp(fev1, df[VOLUME], df[FLOW_EXPIRATORY]))
fev1_insp = float(np.interp(fev1, df[VOLUME], df[FLOW_INSPIRATORY]))
df_fev1_line = pd.DataFrame({"volume": [fev1, fev1], "flow": [fev1_insp, fev1_exp]})
df_fev1_label = pd.DataFrame({"volume": [fev1], "flow": [fev1_exp * 0.5], "label": ["FEV₁"]})

# Expiration / Inspiration region labels, in the empty top-left and bottom-left corners
df_regions = pd.DataFrame(
    {
        "volume": [0.04 * x_max] * 2,
        "flow": [y_domain[1] - 0.03 * (y_domain[1] - y_domain[0]), y_domain[0] + 0.03 * (y_domain[1] - y_domain[0])],
        "label": ["Expiration", "Inspiration"],
    }
)

# Zero-flow reference line
df_zero = pd.DataFrame({"volume": x_domain, "flow": [0, 0]})

# Color and dash scales for the legend
color_scale = alt.Scale(domain=["Measured", "Predicted"], range=[BRAND, PREDICTED])
dash_scale = alt.Scale(domain=["Measured", "Predicted"], range=[[1, 0], [8, 6]])

# Nearest selection for interactive hover tooltip (Altair-distinctive)
nearest = alt.selection_point(nearest=True, on="pointerover", fields=["order"], empty=False)

x_axis = alt.X("volume:Q", title=VOLUME, scale=alt.Scale(domain=x_domain, nice=False), axis=alt.Axis(tickCount=6))
y_axis = alt.Y("flow:Q", title=FLOW_TITLE, scale=alt.Scale(domain=y_domain, nice=False), axis=alt.Axis(tickCount=6))

zero_line = (
    alt.Chart(df_zero)
    .mark_line(strokeWidth=1.2, strokeDash=[4, 4], color=INK_MUTED, opacity=0.6)
    .encode(x=x_axis, y=y_axis)
)

# Main loops with legend
curves = (
    alt.Chart(df_all)
    .mark_line()
    .encode(
        x=x_axis,
        y=y_axis,
        order="order:Q",
        color=alt.Color(
            "curve:N",
            title=None,
            scale=color_scale,
            legend=alt.Legend(labelFontSize=12, symbolStrokeWidth=3, orient="bottom-right", offset=-6),
        ),
        strokeDash=alt.StrokeDash("curve:N", title=None, scale=dash_scale, legend=None),
        strokeWidth=alt.condition(alt.datum.curve == "Measured", alt.value(3.5), alt.value(2)),
    )
)

# Interactive hover layer (reveals flow/volume on the measured loop)
tooltip_points = (
    alt.Chart(df_measured)
    .mark_point(opacity=0, size=80)
    .encode(
        x="volume:Q",
        y="flow:Q",
        tooltip=[
            alt.Tooltip("volume:Q", title=VOLUME, format=".2f"),
            alt.Tooltip("flow:Q", title=FLOW_TITLE, format=".2f"),
        ],
    )
    .add_params(nearest)
)
hover_rule = (
    alt.Chart(df_measured)
    .mark_rule(color=INK_SOFT, strokeWidth=1, strokeDash=[3, 3])
    .encode(x="volume:Q")
    .transform_filter(nearest)
)
hover_point = (
    alt.Chart(df_measured)
    .mark_point(size=120, filled=True, color=BRAND)
    .encode(x="volume:Q", y="flow:Q")
    .transform_filter(nearest)
)

# PEF focal marker and label (label sits inside the loop, clear of both curves)
pef_point = alt.Chart(df_pef).mark_point(size=260, filled=True, color=PEF_RED).encode(x="volume:Q", y="flow:Q")
pef_label = (
    alt.Chart(df_pef)
    .mark_text(align="left", dx=14, dy=62, fontSize=13, fontWeight="bold", color=PEF_RED)
    .encode(x="volume:Q", y="flow:Q", text="label:N")
)

# FEV1 vertical reference line with label
fev1_line = (
    alt.Chart(df_fev1_line)
    .mark_line(strokeWidth=1.5, strokeDash=[6, 4], color=FEV1_BLUE, opacity=0.8)
    .encode(x="volume:Q", y="flow:Q")
)
fev1_label = (
    alt.Chart(df_fev1_label)
    .mark_text(fontSize=12, fontWeight="bold", color=FEV1_BLUE, align="right", dx=-8)
    .encode(x="volume:Q", y="flow:Q", text="label:N")
)

# Clinical values text block
clinical_text = (
    alt.Chart(df_clinical)
    .mark_text(align="left", fontSize=12, lineBreak="\n", lineHeight=16, color=INK, fontWeight="bold")
    .encode(x="volume:Q", y="flow:Q", text="label:N")
)

# Region labels
region_labels = (
    alt.Chart(df_regions)
    .mark_text(fontSize=13, color=INK_MUTED, fontStyle="italic", align="left", baseline="middle")
    .encode(x="volume:Q", y="flow:Q", text="label:N")
)

# Title — scale fontsize off the 67-char baseline
title_text = "spirometry-flow-volume · python · altair · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title_text)))

chart = (
    (
        zero_line
        + curves
        + tooltip_points
        + hover_rule
        + hover_point
        + fev1_line
        + fev1_label
        + pef_point
        + pef_label
        + clinical_text
        + region_labels
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=title_fontsize, anchor="start", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domain=False,
        gridColor=INK,
        gridOpacity=0.12,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_legend(
        labelFontSize=12, fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, padding=8, cornerRadius=4
    )
)

# Save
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
