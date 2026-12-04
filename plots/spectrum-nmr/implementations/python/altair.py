"""anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.signal import find_peaks


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
FONT = "Helvetica Neue, Arial, sans-serif"

# Constants
MULTIPLICITY = {1: "singlet", 2: "doublet", 3: "triplet", 4: "quartet"}  # NMR names for the number of lines

# Columns: set these to your table's column names
SHIFT = "Chemical shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity (a.u.)"  # role: intensity
SIGNAL = "Signal"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Synthetic 1H NMR spectrum of ethanol (CH3-CH2-OH) at 300 MHz; SIGNAL names the group a stretch of the axis belongs to
np.random.seed(42)
shift = np.linspace(-0.5, 5.0, 5000)
width = 0.004  # Lorentzian half-width
j = 0.023  # coupling constant in ppm (about 7 Hz at 300 MHz)


def lorentzian(center, height, hw=width):
    return height / (1 + ((shift - center) / hw) ** 2)


intensity = lorentzian(0.0, 0.3, 0.015)  # TMS reference singlet
intensity += lorentzian(1.18 - j, 0.50) + lorentzian(1.18, 1.00) + lorentzian(1.18 + j, 0.50)  # CH3 triplet 1:2:1
intensity += lorentzian(2.61, 0.35, 0.02)  # OH singlet
for offset, height in {-1.5: 0.25, -0.5: 0.75, 0.5: 0.75, 1.5: 0.25}.items():  # CH2 quartet 1:3:3:1
    intensity += lorentzian(3.69 + offset * j, height)
intensity = np.clip(intensity + np.random.normal(0, 0.003, len(shift)), 0, None)

signal = np.full(len(shift), "", dtype=object)
for name, (lo, hi) in {"TMS": (-0.08, 0.08), "CH₃": (1.02, 1.34), "OH": (2.50, 2.72), "CH₂": (3.52, 3.86)}.items():
    signal[(shift >= lo) & (shift <= hi)] = name

df = pd.DataFrame({SHIFT: shift, INTENSITY: intensity, SIGNAL: signal})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SHIFT_F, INTENSITY_F = SHIFT.translate(ESCAPE), INTENSITY.translate(ESCAPE)

# One row per signal group: its extent, tallest line, center of its lines and number of lines
signals = []
for name, rows in df[df[SIGNAL] != ""].groupby(SIGNAL, sort=False):
    lines, _ = find_peaks(rows[INTENSITY].to_numpy(), prominence=0.05)
    signals.append(
        {
            "name": name,
            "x_start": rows[SHIFT].min(),
            "x_end": rows[SHIFT].max(),
            "top": rows[INTENSITY].max(),
            "center": rows[SHIFT].to_numpy()[lines].mean(),
            "lines": len(lines),
        }
    )
signals = pd.DataFrame(signals)
signals["label"] = [
    f"{r['name']} ({MULTIPLICITY.get(r['lines'], str(r['lines']) + ' lines')})\n{round(r['center'], 2) + 0.0:.2f} ppm"
    for _, r in signals.iterrows()
]

# NMR convention: high ppm on left (reversed x-axis)
x_scale = alt.Scale(domain=[df[SHIFT].max(), df[SHIFT].min()], nice=False)
y_scale = alt.Scale(domain=[0, df[INTENSITY].max() * 1.35])

# Nearest-point selection for interactive highlight
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[SHIFT], empty=False)

# Subtle background region shading for peak groups
region_shading = (
    alt.Chart(signals)
    .mark_rect(opacity=0.12, color=BRAND, cornerRadius=3)
    .encode(x=alt.X("x_start:Q", scale=x_scale), x2="x_end:Q", y=alt.Y("y_start:Q", scale=y_scale), y2="y_end:Q")
    .transform_calculate(y_start="0", y_end="datum.top * 1.03")
)

# Dashed vertical drop-lines at peak centers
drop_rules = (
    alt.Chart(signals)
    .mark_rule(color=BRAND, opacity=0.35, strokeDash=[4, 4], strokeWidth=1)
    .encode(x=alt.X("center:Q", scale=x_scale), y=alt.Y("y_base:Q", scale=y_scale), y2="top:Q")
    .transform_calculate(y_base="0")
)

# Spectrum line — Imprint brand green (#009E73) as first (only) series
spectrum = (
    alt.Chart(df)
    .mark_line(color=BRAND, strokeWidth=1.5)
    .encode(
        x=alt.X(SHIFT_F, type="quantitative", scale=x_scale, title=SHIFT),
        y=alt.Y(INTENSITY_F, type="quantitative", scale=y_scale, title=INTENSITY),
        tooltip=[
            alt.Tooltip(SHIFT_F, type="quantitative", title=SHIFT, format=".2f"),
            alt.Tooltip(INTENSITY_F, type="quantitative", title=INTENSITY, format=".3f"),
        ],
    )
)

# Interactive crosshair rule on hover
crosshair = (
    alt.Chart(df)
    .mark_rule(color=INK_MUTED, strokeWidth=0.8, strokeDash=[3, 3])
    .encode(x=alt.X(SHIFT_F, type="quantitative", scale=x_scale))
    .transform_filter(nearest)
)

# Hover point indicator
hover_point = (
    alt.Chart(df)
    .mark_circle(size=50, color=BRAND, opacity=0.8)
    .encode(
        x=alt.X(SHIFT_F, type="quantitative", scale=x_scale), y=alt.Y(INTENSITY_F, type="quantitative", scale=y_scale)
    )
    .transform_filter(nearest)
)

# Invisible voronoi layer for nearest-point selection
selectors = (
    alt.Chart(df)
    .mark_point(size=1, opacity=0)
    .encode(x=alt.X(SHIFT_F, type="quantitative", scale=x_scale))
    .add_params(nearest)
)

# Peak annotation labels
peak_labels = (
    alt.Chart(signals)
    .mark_text(fontSize=11, fontWeight="bold", lineBreak="\n", align="center", dy=-18, font=FONT, color=INK)
    .encode(x=alt.X("center:Q", scale=x_scale), y=alt.Y("top:Q", scale=y_scale), text="label:N")
)

chart = (
    alt.layer(region_shading, drop_rules, spectrum, selectors, crosshair, hover_point, peak_labels)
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
            font=FONT,
            color=INK,
            subtitle="Ethanol ¹H NMR — Synthetic 300 MHz Spectrum",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
            subtitleFont=FONT,
            subtitleFontStyle="italic",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        titleFont=FONT,
        titleFontWeight="normal",
        labelColor=INK_SOFT,
        labelFont=FONT,
        grid=False,
        domainColor=INK_SOFT,
        domainWidth=0.8,
        tickColor=INK_SOFT,
        tickSize=5,
        tickWidth=0.8,
    )
    .configure_title(font=FONT, color=INK)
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
