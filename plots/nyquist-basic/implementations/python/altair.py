"""anyplot.ai
nyquist-basic: Nyquist Plot for Control Systems
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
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

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CRITICAL_COLOR = IMPRINT_PALETTE[4]  # semantic red for the critical point
CROSS_COLOR = IMPRINT_PALETTE[3]  # ochre for the phase crossover

# Constants
CRITICAL_POINT = (-1.0, 0.0)  # the Nyquist criterion encircles this point
POS_BRANCH = "ω ≥ 0"
NEG_BRANCH = "ω ≤ 0 (mirror)"
ARROW_POSITIONS = (0.25, 0.7)  # share of the curve's arc length where a direction arrow sits

# Columns: set these to your table's column names
REAL = "Real"  # role: real
IMAGINARY = "Imaginary"  # role: imaginary
FREQUENCY = "Frequency (rad/s)"  # role: frequency
BRANCH = "Branch"  # role: extra
LABEL = "Label"  # role: extra
ANGLE = "Angle"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("loop_response.csv")
# Open-loop response G(s) = 5 / ((s+1)(0.5s+1)(0.1s+1)), a stable third-order system
omega = np.logspace(-2, 3, 650)
s = 1j * omega
G = 5.0 / ((s + 1.0) * (0.5 * s + 1.0) * (0.1 * s + 1.0))
df = pd.DataFrame({REAL: G.real, IMAGINARY: G.imag, FREQUENCY: omega})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
fx, fy, fb, fl, fa = (name.translate(ESCAPE) for name in (REAL, IMAGINARY, BRANCH, LABEL, ANGLE))

# Negative frequencies mirror the curve about the real axis
positive = df.copy()
positive[BRANCH] = POS_BRANCH
mirror = df.copy()
mirror[IMAGINARY] = -df[IMAGINARY]
mirror[FREQUENCY] = -df[FREQUENCY]
mirror[BRANCH] = NEG_BRANCH
curves = pd.concat([positive, mirror], ignore_index=True)
curves["order"] = np.arange(len(curves))

# Square window with equal spans, fitted to the data, so that the unit circle is circular
re_lo = min(df[REAL].min(), CRITICAL_POINT[0], -1.0)
re_hi = max(df[REAL].max(), 1.0)
im_max = max(df[IMAGINARY].abs().max(), 1.0)
half_span = 1.1 * max(re_hi - re_lo, 2 * im_max) / 2
re_mid = (re_lo + re_hi) / 2
x_scale = alt.Scale(domain=[re_mid - half_span, re_mid + half_span], nice=False)
y_scale = alt.Scale(domain=[-half_span, half_span], nice=False)

theta = np.linspace(0, 2 * np.pi, 200)
unit_circle = pd.DataFrame({REAL: np.cos(theta), IMAGINARY: np.sin(theta), "order": np.arange(len(theta))})
critical = pd.DataFrame({REAL: [CRITICAL_POINT[0]], IMAGINARY: [CRITICAL_POINT[1]]})
critical[LABEL] = [["Critical point", f"({CRITICAL_POINT[0]:g}, {CRITICAL_POINT[1]:g})"]]

# Gain crossover: |G| = 1; phase crossover: the imaginary part changes sign
gain_idx = int(np.argmin(np.abs(np.hypot(df[REAL], df[IMAGINARY]) - 1.0)))
sign_change = np.flatnonzero(np.diff(np.sign(df[IMAGINARY])))
phase_idx = int(sign_change[0]) if len(sign_change) else gain_idx
crossovers = df.iloc[[gain_idx, phase_idx]].copy()
crossovers[LABEL] = [
    [f"ω ≈ {df[FREQUENCY].iloc[gain_idx]:.1f} (|G| = 1)"],
    [f"ω ≈ {df[FREQUENCY].iloc[phase_idx]:.1f}", "(phase ×)"],
]
gain_point, phase_point = crossovers.iloc[[0]], crossovers.iloc[[1]]

# Direction arrows: triangles turned along the curve towards increasing frequency
steps = np.hypot(np.diff(df[REAL]), np.diff(df[IMAGINARY]))
arc = np.concatenate([[0.0], np.cumsum(steps)]) / steps.sum()
arrow_idx = [min(int(np.searchsorted(arc, share)), len(df) - 2) for share in ARROW_POSITIONS]
dx = df[REAL].to_numpy()[np.array(arrow_idx) + 1] - df[REAL].to_numpy()[arrow_idx]
dy = df[IMAGINARY].to_numpy()[np.array(arrow_idx) + 1] - df[IMAGINARY].to_numpy()[arrow_idx]
heading = np.degrees(np.arctan2(dx, dy))  # clockwise from "up"
arrows_pos = df.iloc[arrow_idx].copy()
arrows_pos[BRANCH] = POS_BRANCH
arrows_pos[ANGLE] = heading
arrows_neg = df.iloc[arrow_idx].copy()
arrows_neg[IMAGINARY] = -df[IMAGINARY].iloc[arrow_idx]
arrows_neg[BRANCH] = NEG_BRANCH
arrows_neg[ANGLE] = np.degrees(np.arctan2(-dx, dy))
arrows = pd.concat([arrows_pos, arrows_neg], ignore_index=True)

branch_color = alt.Scale(domain=[POS_BRANCH, NEG_BRANCH], range=IMPRINT_PALETTE[:2])
highlight = alt.selection_point(fields=[BRANCH], bind="legend")

unit_circle_layer = (
    alt.Chart(unit_circle)
    .mark_line(strokeWidth=1.5, strokeDash=[5, 4], color=INK_SOFT, opacity=0.5)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        order="order:Q",
    )
)

curve_layer = (
    alt.Chart(curves)
    .mark_line(strokeWidth=2.5)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale, title=REAL),
        y=alt.Y(fy, type="quantitative", scale=y_scale, title=IMAGINARY),
        color=alt.Color(
            fb,
            type="nominal",
            title=BRANCH,
            scale=branch_color,
            legend=alt.Legend(symbolSize=150, symbolStrokeWidth=2.5, orient="top-right", offset=4, padding=8),
        ),
        opacity=alt.condition(
            highlight,
            alt.Opacity(
                fb, type="nominal", scale=alt.Scale(domain=[POS_BRANCH, NEG_BRANCH], range=[0.9, 0.35]), legend=None
            ),
            alt.value(0.2),
        ),
        order="order:Q",
        tooltip=[
            alt.Tooltip(fb, type="nominal", title=BRANCH),
            alt.Tooltip(fx, type="quantitative", title=REAL, format=".3f"),
            alt.Tooltip(fy, type="quantitative", title=IMAGINARY, format=".3f"),
            alt.Tooltip(FREQUENCY.translate(ESCAPE), type="quantitative", title=FREQUENCY, format=".3f"),
        ],
    )
    .add_params(highlight)
)

critical_ring = (
    alt.Chart(critical)
    .mark_point(shape="circle", size=650, strokeWidth=2, color=CRITICAL_COLOR, filled=False, opacity=0.3)
    .encode(x=alt.X(fx, type="quantitative", scale=x_scale), y=alt.Y(fy, type="quantitative", scale=y_scale))
)
critical_cross = (
    alt.Chart(critical)
    .mark_point(shape="cross", size=380, strokeWidth=3.5, color=CRITICAL_COLOR, filled=False)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        tooltip=[alt.Tooltip(fl, type="nominal", title="Critical point")],
    )
)
critical_text = (
    alt.Chart(critical)
    .mark_text(fontSize=10, fontWeight="bold", color=INK, align="left", dx=-28, dy=-42)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        text=alt.Text(fl),
    )
)

gain_layer = (
    alt.Chart(gain_point)
    .mark_point(shape="circle", size=130, color=IMPRINT_PALETTE[0], filled=True, opacity=0.9)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        tooltip=[alt.Tooltip(fl, type="nominal", title="Gain crossover")],
    )
)
gain_text = (
    alt.Chart(gain_point)
    .mark_text(fontSize=10, color=INK_SOFT, fontWeight="bold", align="left", dx=18, dy=0)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        text=alt.Text(fl),
    )
)
phase_layer = (
    alt.Chart(phase_point)
    .mark_point(shape="diamond", size=180, color=CROSS_COLOR, filled=True, opacity=0.85)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        tooltip=[alt.Tooltip(fl, type="nominal", title="Phase crossover")],
    )
)
phase_text = (
    alt.Chart(phase_point)
    .mark_text(fontSize=10, color=CROSS_COLOR, fontWeight="bold", align="left", dx=14, dy=-34)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        text=alt.Text(fl),
    )
)

arrow_layer = (
    alt.Chart(arrows)
    .mark_point(shape="triangle-up", size=200, filled=True, opacity=0.9)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale),
        y=alt.Y(fy, type="quantitative", scale=y_scale),
        angle=alt.Angle(fa, type="quantitative", scale=None),
        color=alt.Color(fb, type="nominal", scale=branch_color, legend=None),
        opacity=alt.Opacity(
            fb, type="nominal", scale=alt.Scale(domain=[POS_BRANCH, NEG_BRANCH], range=[0.9, 0.35]), legend=None
        ),
    )
)

chart = (
    alt.layer(
        unit_circle_layer,
        curve_layer,
        critical_ring,
        critical_cross,
        critical_text,
        gain_layer,
        gain_text,
        phase_layer,
        phase_text,
        arrow_layer,
    )
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": 10, "top": 10, "bottom": 10, "right": 50},
        background=PAGE_BG,
        title=alt.Title(
            "nyquist-basic · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle="G(s) = 5 / (s+1)(0.5s+1)(0.1s+1)  ·  Open-Loop Frequency Response",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=8,
            anchor="start",
            offset=8,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke="transparent")
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
        titleFontWeight="bold",
        titlePadding=10,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=10,
        labelFontSize=10,
    )
    .interactive()
)

# Save
TW, TH = 2400, 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
