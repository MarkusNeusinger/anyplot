"""anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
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

# Imprint palette: position 1 is the measured loop; red and blue are semantic roles
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # measured loop, always the first series
PEF_RED = IMPRINT_PALETTE[4]  # focal Peak Expiratory Flow marker
FEV1_BLUE = IMPRINT_PALETTE[2]  # FEV1 reference

# Constants
FEV1_SHARE = 2 / 3  # FEV1 as a share of FVC; the loop has no time axis, so FEV1 is stated, not read

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = pd.read_csv("loops.csv")
# One row per volume step; each limb is its own flow column, inspiratory flow is negative.
rng = np.random.default_rng(42)


def limbs(fvc, pef, insp_peak, noise):
    """Volume grid, expiratory flow (sharp rise to PEF, then decline) and U-shaped inspiratory flow."""
    n = 150
    volume = np.linspace(0, fvc, n)
    peak_at = int(n * 0.12)
    rise = np.linspace(0, pef, peak_at + 1)
    share = (volume[peak_at:] - volume[peak_at]) / (fvc - volume[peak_at])
    flow_exp = np.concatenate([rise, (pef * (1 - share**0.85))[1:]])
    flow_exp = np.clip(flow_exp + rng.normal(0, noise, n), 0, None)
    flow_insp = -insp_peak * np.sin(np.linspace(0, np.pi, n)) + rng.normal(0, noise, n)
    flow_exp[[0, -1]] = 0
    flow_insp[[0, -1]] = 0
    return volume, flow_exp, flow_insp


volume, flow_exp, flow_insp = limbs(4.8, 9.5, 5.5, 0.015)
volume_pred, flow_pred_exp, flow_pred_insp = limbs(5.2, 10.5, 6.2, 0.0)
df = pd.DataFrame(
    {
        VOLUME: volume,
        FLOW_EXP: flow_exp,
        FLOW_INSP: flow_insp,
        VOLUME_PRED: volume_pred,
        FLOW_PRED_EXP: flow_pred_exp,
        FLOW_PRED_INSP: flow_pred_insp,
    }
)

# Plot: reads only df and the constants above
FLOW, CURVE, SAMPLE = "Flow (L/s)", "Curve", "Sample"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
V, F, C, S = (name.translate(ESCAPE) for name in (VOLUME, FLOW, CURVE, SAMPLE))

# Closed loops: expiratory limb out to full volume, inspiratory limb back to zero
curves = ["Measured", "Predicted"]
loops = []
for name, vol, up, down in [
    (curves[0], VOLUME, FLOW_EXP, FLOW_INSP),
    (curves[1], VOLUME_PRED, FLOW_PRED_EXP, FLOW_PRED_INSP),
]:
    loop_df = pd.DataFrame(
        {
            VOLUME: pd.concat([df[vol], df[vol][::-1]], ignore_index=True),
            FLOW: pd.concat([df[up], df[down][::-1]], ignore_index=True),
            CURVE: name,
        }
    )
    loop_df[SAMPLE] = np.arange(len(loop_df))
    loops.append(loop_df)
long = pd.concat(loops, ignore_index=True)
measured = long[long[CURVE] == curves[0]]
vol_max = long[VOLUME].max()
flow_max, flow_min = long[FLOW].max(), long[FLOW].min()
fvc = measured[VOLUME].max()
fev1 = fvc * FEV1_SHARE
peak = measured.loc[measured[FLOW].idxmax()]
pef = peak[FLOW]
x_lo, x_hi = -0.06 * vol_max, 1.08 * vol_max
y_lo, y_hi = 1.3 * flow_min, 1.15 * flow_max

x_axis = alt.X(V, type="quantitative", title=VOLUME, scale=alt.Scale(domain=[x_lo, x_hi]))
y_axis = alt.Y(F, type="quantitative", title=FLOW, scale=alt.Scale(domain=[y_lo, y_hi]))

# Zero-flow reference line between the expiratory and inspiratory limbs
zero_line = (
    alt.Chart(pd.DataFrame({VOLUME: [x_lo, x_hi], FLOW: [0, 0]}))
    .mark_line(strokeWidth=1.2, strokeDash=[4, 4], color=INK_MUTED, opacity=0.6)
    .encode(x=x_axis, y=y_axis)
)

# Both loops: measured solid and heavy, predicted dashed and thinner
curve_lines = (
    alt.Chart(long)
    .mark_line()
    .encode(
        x=x_axis,
        y=y_axis,
        order=alt.Order(S, type="quantitative"),
        color=alt.Color(
            C,
            type="nominal",
            title=None,
            sort=None,
            scale=alt.Scale(domain=curves, range=[BRAND, INK_MUTED]),
            legend=alt.Legend(labelFontSize=12, symbolStrokeWidth=3, orient="top-right", offset=-6),
        ),
        strokeDash=alt.StrokeDash(
            C,
            type="nominal",
            title=None,
            sort=None,
            scale=alt.Scale(domain=curves, range=[[1, 0], [8, 6]]),
            legend=None,
        ),
        strokeWidth=alt.condition(alt.datum[CURVE] == curves[0], alt.value(3.5), alt.value(2)),
    )
)

# Interactive hover on the measured loop: nearest point, guide rule and tooltip
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[SAMPLE], empty=False)
hover_points = (
    alt.Chart(measured)
    .mark_point(opacity=0, size=80)
    .encode(
        x=V,
        y=F,
        tooltip=[
            alt.Tooltip(V, type="quantitative", title=VOLUME, format=".2f"),
            alt.Tooltip(F, type="quantitative", title=FLOW, format=".2f"),
        ],
    )
    .add_params(nearest)
)
hover_rule = (
    alt.Chart(measured)
    .mark_rule(color=INK_SOFT, strokeWidth=1, strokeDash=[3, 3])
    .encode(x=V)
    .transform_filter(nearest)
)
hover_point = (
    alt.Chart(measured).mark_point(size=120, filled=True, color=BRAND).encode(x=V, y=F).transform_filter(nearest)
)

# PEF focal marker and label, on the highest point of the measured expiratory limb
df_pef = pd.DataFrame({VOLUME: [peak[VOLUME]], FLOW: [pef], "label": [f"PEF = {pef:.1f} L/s"]})
pef_point = alt.Chart(df_pef).mark_point(size=260, filled=True, color=PEF_RED).encode(x=V, y=F)
pef_label = (
    alt.Chart(df_pef)
    .mark_text(align="left", dx=14, dy=-12, fontSize=13, fontWeight="bold", color=PEF_RED)
    .encode(x=V, y=F, text="label:N")
)

# FEV1 vertical reference at its volume, with its label above
df_fev1 = pd.DataFrame({VOLUME: [fev1, fev1], FLOW: [0.27 * flow_min, 0.82 * pef]})
fev1_line = (
    alt.Chart(df_fev1).mark_line(strokeWidth=1.5, strokeDash=[6, 4], color=FEV1_BLUE, opacity=0.8).encode(x=V, y=F)
)
df_fev1_label = pd.DataFrame({VOLUME: [fev1], FLOW: [0.88 * pef], "label": ["FEV₁"]})
fev1_label = (
    alt.Chart(df_fev1_label)
    .mark_text(fontSize=13, fontWeight="bold", color=FEV1_BLUE, dy=-6)
    .encode(x=V, y=F, text="label:N")
)

# Clinical values text block
df_clinical = pd.DataFrame(
    {
        VOLUME: [0.83 * fvc],
        FLOW: [0.95 * pef],
        "label": [f"FVC = {fvc:.1f} L\nFEV₁ = {fev1:.1f} L\nPEF = {pef:.1f} L/s"],
    }
)
clinical_text = (
    alt.Chart(df_clinical)
    .mark_text(align="left", fontSize=13, lineBreak="\n", lineHeight=17, color=INK, fontWeight="bold")
    .encode(x=V, y=F, text="label:N")
)

# Expiration / Inspiration region labels
df_regions = pd.DataFrame(
    {
        VOLUME: [long[VOLUME].min() + 0.04 * vol_max] * 2,
        FLOW: [1.1 * flow_max, 0.9 * flow_min],
        "label": ["Expiration", "Inspiration"],
    }
)
region_labels = (
    alt.Chart(df_regions)
    .mark_text(fontSize=14, color=INK_MUTED, fontStyle="italic", align="left")
    .encode(x=V, y=F, text="label:N")
)

# Title: the 53-character mandated title stays under the 67-character baseline, so it keeps 16 px
title_text = "spirometry-flow-volume · python · altair · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title_text)))

chart = (
    alt.layer(
        zero_line,
        curve_lines,
        hover_points,
        hover_rule,
        hover_point,
        fev1_line,
        fev1_label,
        pef_point,
        pef_label,
        clinical_text,
        region_labels,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=title_fontsize, anchor="start", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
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
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
