""" anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os
import sys


# Remove the script's own directory from sys.path before importing altair;
# this file is named altair.py which otherwise shadows the installed library.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (positions 1-8, theme-independent)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CLR_CURVE = IMPRINT_PALETTE[0]  # pH curve (first series)
CLR_DERIV = IMPRINT_PALETTE[1]  # dpH/dV derivative (second series)
CLR_EQUIV = IMPRINT_PALETTE[4]  # equivalence point (semantic red)

# Constants
PH_MIN, PH_MAX = 0, 14  # the full pH scale, as the spec asks
NEUTRAL_PH = 7  # reference line: neutral water
DERIV_DISPLAY_MAX = 25.0  # cap the derivative axis so the trend outside the spike stays visible

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# Strong acid / strong base: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
c_acid, v_acid, c_base = 0.1, 25.0, 0.1
v_equiv = c_acid * v_acid / c_base
volume = np.unique(
    np.concatenate(
        [
            np.linspace(0.1, v_equiv - 0.5, 60),
            np.linspace(v_equiv - 0.5, v_equiv - 0.01, 30),
            np.linspace(v_equiv + 0.01, v_equiv + 0.5, 30),
            np.linspace(v_equiv + 0.5, 50.0, 50),
        ]
    )
)
volume = np.insert(volume, np.searchsorted(volume, v_equiv), v_equiv)
excess_acid = c_acid * v_acid - c_base * volume  # mol of H+ left (negative: OH- in excess)
total_volume = v_acid + volume
excess = np.maximum(np.abs(excess_acid), 1e-10)  # floor keeps log10 finite at the equivalence point
ph = np.where(
    excess_acid > 1e-10,
    -np.log10(excess / total_volume),
    np.where(excess_acid < -1e-10, 14.0 + np.log10(excess / total_volume), 7.0),
)
df = pd.DataFrame({VOLUME: volume, PH: ph})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
F_VOL, F_PH = VOLUME.translate(ESCAPE), PH.translate(ESCAPE)
DERIV = "dpH/dV (pH/mL)"
F_DERIV = DERIV.translate(ESCAPE)

df[DERIV] = np.nan_to_num(np.gradient(df[PH].to_numpy(), df[VOLUME].to_numpy()), nan=0.0, posinf=0.0, neginf=0.0)

# The equivalence point is where the curve is steepest
eq = df.loc[df[DERIV].idxmax()]
eq_volume, eq_ph = float(eq[VOLUME]), float(eq[PH])

x_scale = alt.Scale(domain=[0, float(df[VOLUME].max())], nice=False)
y_scale = alt.Scale(domain=[PH_MIN, PH_MAX])
deriv_scale = alt.Scale(domain=[0, DERIV_DISPLAY_MAX])

equiv_line = pd.DataFrame({VOLUME: [eq_volume, eq_volume], PH: [PH_MIN, PH_MAX]})
equiv_point = pd.DataFrame({VOLUME: [eq_volume], PH: [eq_ph]})
ref_line_df = pd.DataFrame({VOLUME: [0.0, df[VOLUME].max()], PH: [NEUTRAL_PH, NEUTRAL_PH]})
equiv_label = pd.DataFrame(
    {
        VOLUME: [eq_volume],
        PH: [PH_MIN + 0.25 * (PH_MAX - PH_MIN)],
        "label": [f"Equivalence point\n{eq_volume:.0f} mL, pH {eq_ph:.1f}"],
    }
)

axis_base = {
    "labelFontSize": 10,
    "titleFontSize": 12,
    "titleFontWeight": "bold",
    "titleColor": INK,
    "labelColor": INK_SOFT,
    "domainColor": INK_SOFT,
    "domainWidth": 1.5,
    "tickColor": INK_SOFT,
    "tickSize": 5,
    "labelPadding": 5,
}
x_axis = alt.Axis(tickCount=10, gridOpacity=0, **axis_base)
y_axis = alt.Axis(titlePadding=10, gridOpacity=0.15, gridWidth=0.5, gridColor=INK, **axis_base)
x_enc = alt.X(F_VOL, type="quantitative", scale=x_scale, title=VOLUME, axis=x_axis)
y_enc = alt.Y(F_PH, type="quantitative", scale=y_scale, title=PH, axis=y_axis)
plain_x, plain_y = x_enc, y_enc

# One shared color scale gives the legend its two entries: the pH curve and the derivative
legend = alt.Legend(
    title=None,
    orient="top-left",
    labelFontSize=10,
    symbolSize=150,
    symbolStrokeWidth=2.5,
    padding=8,
    cornerRadius=4,
    fillColor=ELEVATED_BG,
    strokeColor=INK_SOFT,
    labelColor=INK_SOFT,
)
series_scale = alt.Scale(domain=[PH, DERIV], range=[CLR_CURVE, CLR_DERIV])
dash_scale = alt.Scale(
    domain=[PH, DERIV], range=[[1, 0], [5, 3]]
)  # solid pH curve, dashed derivative; the legend follows

ref_line = (
    alt.Chart(ref_line_df)
    .mark_line(strokeWidth=1, strokeDash=[4, 4], color=INK_MUTED, opacity=0.6)
    .encode(x=plain_x, y=plain_y)
)
titration_line = (
    alt.Chart(df)
    .transform_calculate(series=f"'{PH}'")
    .mark_line(strokeWidth=3, interpolate="monotone")
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color("series:N", scale=series_scale, legend=legend),
        strokeDash=alt.StrokeDash("series:N", scale=dash_scale, legend=legend),
        tooltip=[
            alt.Tooltip(F_VOL, type="quantitative", title="Volume (mL)", format=".1f"),
            alt.Tooltip(F_PH, type="quantitative", title=PH, format=".2f"),
        ],
    )
)
equiv_vline = (
    alt.Chart(equiv_line)
    .mark_line(strokeWidth=1.5, strokeDash=[8, 5], color=CLR_EQUIV, opacity=0.7)
    .encode(x=plain_x, y=plain_y)
)
equiv_marker = (
    alt.Chart(equiv_point)
    .mark_point(size=200, shape="diamond", filled=True, color=CLR_EQUIV, stroke=PAGE_BG, strokeWidth=2.0)
    .encode(x=plain_x, y=plain_y)
)
equiv_annotation = (
    alt.Chart(equiv_label)
    .mark_text(fontSize=11, fontWeight="bold", color=CLR_EQUIV, align="left", dx=10, lineBreak="\n")
    .encode(x=plain_x, y=plain_y, text=alt.Text("label:N"))
)

deriv_line = (
    alt.Chart(df)
    .transform_calculate(series=f"'{DERIV}'")
    .mark_line(strokeWidth=2, interpolate="monotone", opacity=0.85, clip=True)
    .encode(
        x=plain_x,
        y=alt.Y(
            F_DERIV,
            type="quantitative",
            scale=deriv_scale,
            title=f"{DERIV}, clipped at {DERIV_DISPLAY_MAX:g}",
            axis=alt.Axis(
                **{**axis_base, "titleColor": CLR_DERIV, "labelColor": CLR_DERIV, "tickColor": CLR_DERIV},
                orient="right",
                domain=False,
                gridOpacity=0,
                titlePadding=10,
            ),
        ),
        color=alt.Color("series:N", scale=series_scale, legend=legend),
        strokeDash=alt.StrokeDash("series:N", scale=dash_scale, legend=legend),
        tooltip=[
            alt.Tooltip(F_VOL, type="quantitative", title="Volume (mL)", format=".1f"),
            alt.Tooltip(F_DERIV, type="quantitative", title=DERIV, format=".2f"),
        ],
    )
)

TITLE = "titration-curve · python · altair · anyplot.ai"
chart = (
    alt.layer(alt.layer(ref_line, titration_line, equiv_vline, equiv_marker, equiv_annotation), deriv_line)
    .resolve_scale(y="independent")
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            TITLE,
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle="HCl (0.1 M, 25 mL) titrated with NaOH (0.1 M)  ·  Strong Acid / Strong Base",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            subtitlePadding=6,
            anchor="start",
            offset=8,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .interactive()
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Safety net for a size off the target: scale down as a whole (never crop), centre on PAGE_BG
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
