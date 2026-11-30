"""anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: altair 6.3.0 | Python 3.14.9
Quality: pending | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: a single series takes the first position
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
MULTIPLETS = {1: "singlet", 2: "doublet", 3: "triplet", 4: "quartet"}  # names of a signal by its number of lines
MIN_LINE_HEIGHT = 0.1  # a local maximum counts as a line above this share of the tallest one
LINE_GAP = 0.03  # a line is the highest point within this distance (ppm)
SIGNAL_GAP = 0.3  # lines further apart than this (ppm) belong to different signals

# Columns: set these to your table's column names
SHIFT = "Chemical shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity (a.u.)"  # role: intensity

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Synthetic 1H NMR spectrum of ethanol (CH3-CH2-OH), 300 MHz, with a TMS reference at 0 ppm
rng = np.random.default_rng(42)
shift = np.linspace(-0.5, 5.0, 5000)
width, coupling = 0.012, 0.07  # Lorentzian half-width and J coupling, both in ppm
lines = [
    (0.0, 0.30, 0.015),  # TMS singlet
    (1.18 - coupling, 0.50, width),  # CH3 triplet, 1:2:1
    (1.18, 1.00, width),
    (1.18 + coupling, 0.50, width),
    (2.61, 0.35, 0.02),  # OH singlet
    (3.69 - 1.5 * coupling, 0.25, width),  # CH2 quartet, 1:3:3:1
    (3.69 - 0.5 * coupling, 0.75, width),
    (3.69 + 0.5 * coupling, 0.75, width),
    (3.69 + 1.5 * coupling, 0.25, width),
]
signal = sum(height / (1 + ((shift - center) / half_width) ** 2) for center, height, half_width in lines)
signal = np.clip(signal + rng.normal(0, 0.0015, len(shift)), 0, None)
df = pd.DataFrame({SHIFT: shift, INTENSITY: signal})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_field, y_field = SHIFT.translate(ESCAPE), INTENSITY.translate(ESCAPE)

# Find the signals: tallest points of their neighbourhood above the threshold, grouped by gap
y = df[INTENSITY].to_numpy()
x = df[SHIFT].to_numpy()
smooth = df[INTENSITY].rolling(5, center=True, min_periods=1).mean()
span = int(LINE_GAP / np.nanmedian(np.diff(x))) * 2 + 1
is_peak = (
    (smooth == smooth.rolling(span, center=True, min_periods=1).max()) & (smooth > MIN_LINE_HEIGHT * np.nanmax(y))
).to_numpy()
peaks = [(x[i], y[i]) for i in np.flatnonzero(is_peak)]  # (shift, intensity) of each line, left to right
signals = []  # one list of lines per signal
for peak in peaks:
    if signals and peak[0] - signals[-1][-1][0] < SIGNAL_GAP:
        signals[-1].append(peak)
    else:
        signals.append([peak])

top = np.nanmax(y)
annotations = pd.DataFrame(
    {
        "center": [np.mean([p[0] for p in s]) for s in signals],
        "low": [s[0][0] - 2 * LINE_GAP for s in signals],
        "high": [s[-1][0] + 2 * LINE_GAP for s in signals],
        "height": [max(p[1] for p in s) for s in signals],
        "label": [
            f"{MULTIPLETS.get(len(s), 'multiplet')}\n{round(np.mean([p[0] for p in s]), 2) + 0.0:.2f} ppm"
            for s in signals
        ],
    }
)
baseline = pd.DataFrame({"zero": [0.0]})

# NMR convention: high ppm on the left
x_scale = alt.Scale(domain=[df[SHIFT].max(), df[SHIFT].min()], nice=False)
y_scale = alt.Scale(domain=[-0.02 * top, top * 1.35], nice=False)

nearest = alt.selection_point(nearest=True, on="pointerover", fields=[SHIFT], empty=False)

# Shaded band behind each signal
bands = (
    alt.Chart(annotations)
    .mark_rect(opacity=0.14, color=BRAND, cornerRadius=3)
    .encode(x=alt.X("high:Q", scale=x_scale), x2="low:Q", y=alt.Y("zero:Q", scale=y_scale), y2="height:Q")
    .transform_calculate(zero="0", height="datum.height * 1.08")
)

# Dashed drop-line at each signal's center
drop_lines = (
    alt.Chart(annotations)
    .mark_rule(color=BRAND, opacity=0.45, strokeDash=[4, 4], strokeWidth=1.2)
    .encode(x=alt.X("center:Q", scale=x_scale), y=alt.Y("zero:Q", scale=y_scale), y2="height:Q")
    .transform_calculate(zero="0")
)

spectrum = (
    alt.Chart(df)
    .mark_line(color=BRAND, strokeWidth=1.6)
    .encode(
        x=alt.X(x_field, type="quantitative", scale=x_scale, title=SHIFT),
        y=alt.Y(y_field, type="quantitative", scale=y_scale, title=INTENSITY),
        tooltip=[
            alt.Tooltip(x_field, type="quantitative", format=".2f", title=SHIFT),
            alt.Tooltip(y_field, type="quantitative", format=".3f", title=INTENSITY),
        ],
    )
)

# Hover: invisible nearest-point layer drives a crosshair and a marker
selectors = (
    alt.Chart(df)
    .mark_point(size=1, opacity=0)
    .encode(x=alt.X(x_field, type="quantitative", scale=x_scale))
    .add_params(nearest)
)
crosshair = (
    alt.Chart(df)
    .mark_rule(color=INK_MUTED, strokeWidth=0.8, strokeDash=[3, 3])
    .encode(x=alt.X(x_field, type="quantitative", scale=x_scale))
    .transform_filter(nearest)
)
hover_point = (
    alt.Chart(df)
    .mark_circle(size=50, color=BRAND, opacity=0.9)
    .encode(x=alt.X(x_field, type="quantitative", scale=x_scale), y=alt.Y(y_field, type="quantitative", scale=y_scale))
    .transform_filter(nearest)
)

peak_labels = (
    alt.Chart(annotations)
    .mark_text(fontSize=11, fontWeight="bold", lineBreak="\n", align="center", baseline="bottom", dy=-22, color=INK)
    .encode(x=alt.X("center:Q", scale=x_scale), y=alt.Y("height:Q", scale=y_scale), text="label:N")
)

chart = (
    alt.layer(bands, drop_lines, spectrum, selectors, crosshair, hover_point, peak_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "spectrum-nmr · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="bold",
            anchor="middle",
            color=INK,
            subtitle="Ethanol ¹H NMR — synthetic 300 MHz spectrum",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
            subtitleFontStyle="italic",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        titleFontWeight="normal",
        labelColor=INK_SOFT,
        grid=False,
        domainColor=INK_SOFT,
        domainWidth=0.8,
        tickColor=INK_SOFT,
        tickSize=5,
        tickWidth=0.8,
    )
    .configure_title(color=INK)
    .interactive()
)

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
