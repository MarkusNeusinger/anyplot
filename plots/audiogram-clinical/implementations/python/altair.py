""" anyplot.ai
audiogram-clinical: Clinical Audiogram
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: severity band fills take the first six positions at low opacity
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Clinical convention (semantic exception): red = right ear, blue = left ear
RIGHT_COLOR = IMPRINT_PALETTE[4]  # Imprint position 5 (matte red)
LEFT_COLOR = IMPRINT_PALETTE[2]  # Imprint position 3 (blue)

# Constants: the standard audiometric axis and severity bands (dB HL), true for any audiogram
DB_MIN, DB_MAX = -10, 120
BANDS = [
    ("Normal", -10, 25),
    ("Mild", 25, 40),
    ("Moderate", 40, 55),
    ("Mod. Severe", 55, 70),
    ("Severe", 70, 90),
    ("Profound", 90, 120),
]

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
THRESHOLD_RIGHT = "Right ear threshold (dB HL)"  # role: threshold_right
THRESHOLD_LEFT = "Left ear threshold (dB HL)"  # role: threshold_left
LEVEL = "Hearing Level (dB HL)"  # role: extra
EAR = "Ear"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("audiogram.csv")
# Bilateral high-frequency sensorineural notch (classic noise-induced pattern): peak at 4 kHz,
# partial recovery at 8 kHz, low frequencies largely intact
df = pd.DataFrame(
    {
        FREQUENCY: [125, 250, 500, 1000, 2000, 4000, 8000],
        THRESHOLD_RIGHT: [10, 10, 15, 20, 35, 65, 55],
        THRESHOLD_LEFT: [15, 15, 20, 25, 40, 70, 60],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FREQ_F, LEVEL_F, EAR_F = FREQUENCY.translate(ESCAPE), LEVEL.translate(ESCAPE), EAR.translate(ESCAPE)

ear_names = {THRESHOLD_RIGHT: "Right Ear (O)", THRESHOLD_LEFT: "Left Ear (X)"}
long_df = df.melt(id_vars=FREQUENCY, value_vars=list(ear_names), var_name=EAR, value_name=LEVEL)
long_df[EAR] = long_df[EAR].map(ear_names)
ear_domain = list(ear_names.values())

freqs = sorted(df[FREQUENCY].unique())
x_scale = alt.Scale(type="log", domain=[min(freqs) / 1.12, max(freqs) * 1.12])
y_scale = alt.Scale(domain=[DB_MIN, DB_MAX], reverse=True)

x_axis = alt.Axis(
    title=FREQUENCY, values=freqs, labelExpr="datum.value >= 1000 ? (datum.value / 1000) + 'k' : datum.value"
)
y_axis = alt.Axis(title=LEVEL, values=list(range(DB_MIN, DB_MAX + 1, 10)))

# Severity bands: rect marks spanning the full view width
band_data = pd.DataFrame(BANDS, columns=["label", "y", "y2"])
band_data["mid_y"] = (band_data["y"] + band_data["y2"]) / 2
# Labels sit at the low-frequency margin, where the ear data stays in the Normal band
band_data["x_label"] = min(freqs) * 1.28

bands = (
    alt.Chart(band_data)
    .mark_rect(opacity=0.15)
    .encode(
        y=alt.Y("y:Q", scale=y_scale),
        y2="y2:Q",
        color=alt.Color(
            "label:N", scale=alt.Scale(domain=band_data["label"].tolist(), range=IMPRINT_PALETTE), legend=None
        ),
    )
)

band_labels = (
    alt.Chart(band_data)
    .mark_text(align="left", fontSize=10, fontStyle="italic")
    .encode(
        x=alt.X("x_label:Q", scale=x_scale),
        y=alt.Y("mid_y:Q", scale=y_scale),
        text="label:N",
        color=alt.value(INK_MUTED),
    )
)

# Interactive selection: click a legend symbol to highlight that ear, dim the other
selection = alt.selection_point(fields=[EAR_F], bind="legend")

color_scale_ears = alt.Scale(domain=ear_domain, range=[RIGHT_COLOR, LEFT_COLOR])
shape_scale_ears = alt.Scale(domain=ear_domain, range=["circle", "cross"])

legend_cfg = alt.Legend(
    title="",
    orient="top-right",
    fillColor=ELEVATED_BG,
    strokeColor=INK_SOFT,
    labelColor=INK_SOFT,
    labelFontSize=11,
    symbolSize=160,
    padding=8,
    symbolStrokeWidth=2.5,
)

lines_layer = (
    alt.Chart(long_df)
    .mark_line(strokeWidth=2.5)
    .encode(
        x=alt.X(FREQ_F, type="quantitative", scale=x_scale, axis=x_axis),
        y=alt.Y(LEVEL_F, type="quantitative", scale=y_scale, axis=y_axis),
        color=alt.Color(EAR_F, type="nominal", scale=color_scale_ears, legend=None),
        detail=alt.Detail(EAR_F, type="nominal"),
        opacity=alt.condition(selection, alt.value(1.0), alt.value(0.2)),
    )
)

# Markers: circle (O) for the right ear, cross (X) for the left ear
points_layer = (
    alt.Chart(long_df)
    .mark_point(size=200, strokeWidth=2.5, filled=False)
    .encode(
        x=alt.X(FREQ_F, type="quantitative", scale=x_scale),
        y=alt.Y(LEVEL_F, type="quantitative", scale=y_scale),
        color=alt.Color(EAR_F, type="nominal", scale=color_scale_ears, legend=legend_cfg),
        shape=alt.Shape(EAR_F, type="nominal", scale=shape_scale_ears, legend=None),
        opacity=alt.condition(selection, alt.value(1.0), alt.value(0.2)),
        tooltip=[
            alt.Tooltip(FREQ_F, type="quantitative", title=FREQUENCY),
            alt.Tooltip(LEVEL_F, type="quantitative", title=LEVEL),
            alt.Tooltip(EAR_F, type="nominal", title=EAR),
        ],
    )
    .add_params(selection)
)

chart = (
    alt.layer(bands, band_labels, lines_layer, points_layer)
    .resolve_scale(color="independent")
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("audiogram-clinical · python · altair · anyplot.ai", fontSize=16, color=INK, fontWeight="bold"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK, fontSize=16, fontWeight="bold")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=10,
    )
    .interactive()
)

# Save PNG and HTML
TW, TH = 2400, 2400

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad (never crop) to the exact canvas target
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
