"""anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: altair 6.2.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-17
"""

import os
import sys


# Prevent self-import: 'python altair.py' adds this file's directory to
# sys.path[0], which would shadow the installed altair package.
_self_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.realpath(p or os.getcwd()) != os.path.realpath(_self_dir)]
del _self_dir

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CLR_MAG = IMPRINT_PALETTE[0]  # magnitude (first series)
CLR_PHASE = IMPRINT_PALETTE[1]  # phase (second series)
CLR_GM = IMPRINT_PALETTE[2]  # gain margin annotation
CLR_PM = IMPRINT_PALETTE[3]  # phase margin annotation

# Constants
REF_MAG_DB = 0  # gain crossover level
REF_PHASE_DEG = -180  # phase crossover level

# Columns: set these to your table's column names
FREQ = "Frequency (rad/s)"  # role: frequency_hz
MAG = "Magnitude (dB)"  # role: magnitude_db
PHASE = "Phase (degrees)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("bode.csv")
# Third-order open-loop transfer function:
# G(s) = 10 / (s+1)(s/10+1)(s/50+1); poles at -1, -10, -50; DC gain = 20 dB
omega = np.logspace(-2, 3, 600)
s = 1j * omega
G = 10.0 / ((s / 1 + 1) * (s / 10 + 1) * (s / 50 + 1))
df = pd.DataFrame({FREQ: omega, MAG: 20 * np.log10(np.abs(G)), PHASE: np.degrees(np.unwrap(np.angle(G)))})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
F, M, P = FREQ.translate(ESCAPE), MAG.translate(ESCAPE), PHASE.translate(ESCAPE)
freq = df[FREQ].to_numpy()
magnitude_db = df[MAG].to_numpy()
phase_deg = df[PHASE].to_numpy()

# Gain crossover frequency (|G| = 0 dB)
sign_changes_mag = np.where(np.diff(np.sign(magnitude_db - REF_MAG_DB)))[0]
gain_cross_idx = sign_changes_mag[0] if len(sign_changes_mag) > 0 else np.argmin(np.abs(magnitude_db - REF_MAG_DB))
gain_cross_freq = freq[gain_cross_idx]
gain_cross_phase = phase_deg[gain_cross_idx]
phase_margin = gain_cross_phase - REF_PHASE_DEG

# Phase crossover frequency (phase = -180°)
sign_changes_phase = np.where(np.diff(np.sign(phase_deg - REF_PHASE_DEG)))[0]
phase_cross_idx = sign_changes_phase[0] if len(sign_changes_phase) > 0 else np.argmin(np.abs(phase_deg - REF_PHASE_DEG))
phase_cross_freq = freq[phase_cross_idx]
phase_cross_mag = magnitude_db[phase_cross_idx]
gain_margin = REF_MAG_DB - phase_cross_mag

# Reference lines
f_span = [freq.min(), freq.max()]
ref_0db = pd.DataFrame({FREQ: f_span, MAG: [REF_MAG_DB] * 2})
ref_180 = pd.DataFrame({FREQ: f_span, PHASE: [REF_PHASE_DEG] * 2})

# Gain margin annotation (on magnitude panel)
gm_line = pd.DataFrame({FREQ: [phase_cross_freq] * 2, MAG: [phase_cross_mag, REF_MAG_DB]})
gm_label = pd.DataFrame(
    {FREQ: [phase_cross_freq], MAG: [phase_cross_mag / 2 + 2], "label": [f"GM = {gain_margin:.1f} dB"]}
)

# Phase margin annotation (on phase panel)
pm_line = pd.DataFrame({FREQ: [gain_cross_freq] * 2, PHASE: [gain_cross_phase, REF_PHASE_DEG]})
pm_label = pd.DataFrame(
    {
        FREQ: [gain_cross_freq],
        PHASE: [(gain_cross_phase + REF_PHASE_DEG) / 2 + 8],
        "label": [f"PM = {phase_margin:.1f}°"],
    }
)

# Crossover point markers
gc_mag_pt = pd.DataFrame({FREQ: [gain_cross_freq], MAG: [REF_MAG_DB]})
pc_mag_pt = pd.DataFrame({FREQ: [phase_cross_freq], MAG: [phase_cross_mag]})
gc_phase_pt = pd.DataFrame({FREQ: [gain_cross_freq], PHASE: [gain_cross_phase]})
pc_phase_pt = pd.DataFrame({FREQ: [phase_cross_freq], PHASE: [REF_PHASE_DEG]})

# Shared axis scales
freq_scale = alt.Scale(type="log", domain=[freq.min(), freq.max()], nice=False)
y_mag_scale = alt.Scale(domain=[-60, magnitude_db.max() + 10])
y_phase_scale = alt.Scale(domain=[-280, phase_deg.max() + 10])

# Interactive crosshair — nearest point on hover
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[FREQ], empty=False)

# ── Magnitude panel ──────────────────────────────────────────────────────────

mag_line = (
    alt.Chart(df)
    .mark_line(strokeWidth=2.5, color=CLR_MAG, interpolate="monotone", clip=True)
    .encode(
        x=alt.X(F, type="quantitative", scale=freq_scale, axis=alt.Axis(labels=False, title="", ticks=False)),
        y=alt.Y(M, type="quantitative", title=MAG, scale=y_mag_scale),
        tooltip=[
            alt.Tooltip(F, type="quantitative", title="ω (rad/s)", format=".2f"),
            alt.Tooltip(M, type="quantitative", title=MAG, format=".1f"),
        ],
    )
)

mag_selectable = (
    alt.Chart(df)
    .mark_point(opacity=0)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(M, type="quantitative", scale=y_mag_scale))
    .add_params(nearest)
)

mag_crosshair = (
    alt.Chart(df)
    .mark_rule(color=INK_MUTED, strokeWidth=0.8, strokeDash=[3, 3])
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale))
    .transform_filter(nearest)
)

mag_ref = (
    alt.Chart(ref_0db)
    .mark_line(strokeWidth=1.5, strokeDash=[8, 6], color=INK_SOFT, opacity=0.7, clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(M, type="quantitative", scale=y_mag_scale))
)

mag_gm_line = (
    alt.Chart(gm_line)
    .mark_line(strokeWidth=2.0, color=CLR_GM, strokeDash=[5, 3], clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(M, type="quantitative", scale=y_mag_scale))
)

mag_gm_label = (
    alt.Chart(gm_label)
    .mark_text(fontSize=10, fontWeight="bold", color=CLR_GM, align="left", dx=10, font="monospace")
    .encode(
        x=alt.X(F, type="quantitative", scale=freq_scale),
        y=alt.Y(M, type="quantitative", scale=y_mag_scale),
        text="label:N",
    )
)

mag_gc_point = (
    alt.Chart(gc_mag_pt)
    .mark_point(size=100, shape="circle", filled=True, color=CLR_MAG, stroke=INK, strokeWidth=1.5, clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(M, type="quantitative", scale=y_mag_scale))
)

mag_pc_point = (
    alt.Chart(pc_mag_pt)
    .mark_point(size=100, shape="diamond", filled=True, color=CLR_GM, stroke=INK, strokeWidth=1.5, clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(M, type="quantitative", scale=y_mag_scale))
)

magnitude_chart = (
    mag_line + mag_ref + mag_gm_line + mag_gm_label + mag_gc_point + mag_pc_point + mag_selectable + mag_crosshair
).properties(
    width=600,
    height=100,
    title=alt.Title(
        "bode-basic · python · altair · anyplot.ai",
        fontSize=16,
        fontWeight="bold",
        color=INK,
        subtitle="G(s) = 10 / (s+1)(s/10+1)(s/50+1)  ·  Open-Loop Frequency Response",
        subtitleFontSize=12,
        subtitleColor=INK_SOFT,
        subtitlePadding=6,
        anchor="start",
        offset=8,
    ),
)

# ── Phase panel ──────────────────────────────────────────────────────────────

phase_line = (
    alt.Chart(df)
    .mark_line(strokeWidth=2.5, color=CLR_PHASE, interpolate="monotone", clip=True)
    .encode(
        x=alt.X(F, type="quantitative", scale=freq_scale, title=FREQ),
        y=alt.Y(P, type="quantitative", title=PHASE, scale=y_phase_scale),
        tooltip=[
            alt.Tooltip(F, type="quantitative", title="ω (rad/s)", format=".2f"),
            alt.Tooltip(P, type="quantitative", title="Phase (°)", format=".1f"),
        ],
    )
)

phase_ref = (
    alt.Chart(ref_180)
    .mark_line(strokeWidth=1.5, strokeDash=[8, 6], color=INK_SOFT, opacity=0.7, clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(P, type="quantitative", scale=y_phase_scale))
)

phase_pm_line = (
    alt.Chart(pm_line)
    .mark_line(strokeWidth=2.0, color=CLR_PM, strokeDash=[5, 3], clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(P, type="quantitative", scale=y_phase_scale))
)

phase_pm_label = (
    alt.Chart(pm_label)
    .mark_text(fontSize=10, fontWeight="bold", color=CLR_PM, align="left", dx=10, font="monospace")
    .encode(
        x=alt.X(F, type="quantitative", scale=freq_scale),
        y=alt.Y(P, type="quantitative", scale=y_phase_scale),
        text="label:N",
    )
)

phase_gc_point = (
    alt.Chart(gc_phase_pt)
    .mark_point(size=100, shape="circle", filled=True, color=CLR_PHASE, stroke=INK, strokeWidth=1.5, clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(P, type="quantitative", scale=y_phase_scale))
)

phase_pc_point = (
    alt.Chart(pc_phase_pt)
    .mark_point(size=100, shape="diamond", filled=True, color=CLR_PM, stroke=INK, strokeWidth=1.5, clip=True)
    .encode(x=alt.X(F, type="quantitative", scale=freq_scale), y=alt.Y(P, type="quantitative", scale=y_phase_scale))
)

phase_chart = (phase_line + phase_ref + phase_pm_line + phase_pm_label + phase_gc_point + phase_pc_point).properties(
    width=600, height=100
)

# ── Compose & configure ──────────────────────────────────────────────────────

chart = (
    alt.vconcat(
        magnitude_chart,
        phase_chart,
        spacing=8,
        background=PAGE_BG,
        padding={"left": 20, "right": 30, "top": 10, "bottom": 10},
    )
    .configure_view(strokeWidth=0, fill=ELEVATED_BG)
    .configure_axis(
        domain=False,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        gridWidth=0.5,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        labelPadding=4,
        tickSize=5,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT)
    .configure_concat(spacing=8)
)

# ── Save PNG (canonical 3200×1800 landscape) ─────────────────────────────────

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
_w, _h = _img.size
if _w > TW or _h > TH:
    raise SystemExit(
        f"altair vl-convert produced {_w}×{_h}, exceeds target {TW}×{TH}. "
        f"Shrink chart .properties(width=, height=) values and re-render."
    )
if _w < TW or _h < TH:
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _w) // 2, (TH - _h) // 2))
    _canvas.save(f"plot-{THEME}.png")

# ── Save interactive HTML ────────────────────────────────────────────────────

chart.save(f"plot-{THEME}.html")
