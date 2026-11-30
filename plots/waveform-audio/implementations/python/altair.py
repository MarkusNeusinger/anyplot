""" anyplot.ai
waveform-audio: Audio Waveform Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the waveform, matte red as the semantic anchor for clipping
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
CLIP_COLOR = IMPRINT_PALETTE[4]

# Constants
CLIP_LEVEL = 1.0  # full scale of normalized audio: samples at or beyond it clip
N_BINS = 600  # min/max envelope bins, one per few screen pixels

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
AMPLITUDE = "Amplitude"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
# Synthetic audio: 440 Hz tone with two harmonics, attack-sustain-release envelope,
# an amplitude dip (0.4-0.7 s) and a short boosted stretch that clips
sample_rate = 22050
duration = 1.5
num_samples = int(sample_rate * duration)
time = np.linspace(0, duration, num_samples)
fundamental = 440
signal = (
    0.6 * np.sin(2 * np.pi * fundamental * time)
    + 0.25 * np.sin(2 * np.pi * 2 * fundamental * time)
    + 0.15 * np.sin(2 * np.pi * 3 * fundamental * time)
)
envelope = np.ones_like(time)
attack = int(0.05 * sample_rate)
release = int(0.3 * sample_rate)
envelope[:attack] = np.linspace(0, 1, attack)
envelope[-release:] = np.linspace(1, 0, release)
# Smooth dip via cosine taper, avoids an abrupt rectangular step
dip_start = int(0.4 * sample_rate)
dip_end = int(0.7 * sample_rate)
transition_len = int(0.035 * sample_rate)
t_fade = np.linspace(0, 1, transition_len)
dip_mult = np.ones_like(time)
dip_mult[dip_start : dip_start + transition_len] = 1.0 - 0.25 * (1 - np.cos(np.pi * t_fade))
dip_mult[dip_start + transition_len : dip_end - transition_len] = 0.5
dip_mult[dip_end - transition_len : dip_end] = 0.5 + 0.25 * (1 - np.cos(np.pi * t_fade))
envelope *= dip_mult
envelope[int(0.15 * sample_rate) : int(0.25 * sample_rate)] *= 1.35
signal = np.clip(signal * envelope, -CLIP_LEVEL, CLIP_LEVEL)
df = pd.DataFrame({TIME: time, AMPLITUDE: signal})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
LOW, HIGH, CLIPPED = f"{AMPLITUDE} min", f"{AMPLITUDE} max", "clipped"
t_f, lo_f, hi_f, amp_f = (c.translate(ESCAPE) for c in (TIME, LOW, HIGH, AMPLITUDE))

# Min/max envelope: each bin keeps the true peak and trough, free of subsampling moiré
n_bins = min(N_BINS, len(df))
bins = np.array_split(np.arange(len(df)), n_bins)
env = pd.DataFrame(
    {
        TIME: [df[TIME].iloc[b].mean() for b in bins],
        LOW: [df[AMPLITUDE].iloc[b].min() for b in bins],
        HIGH: [df[AMPLITUDE].iloc[b].max() for b in bins],
    }
)
env[CLIPPED] = (env[HIGH] >= 0.99 * CLIP_LEVEL) | (env[LOW] <= -0.99 * CLIP_LEVEL)

x_enc = alt.X(t_f, type="quantitative", title=TIME, axis=alt.Axis(format=".2f", tickCount=8, grid=False))
y_enc = alt.Y(
    lo_f,
    type="quantitative",
    title=AMPLITUDE,
    scale=alt.Scale(domain=[-1.05 * CLIP_LEVEL, 1.05 * CLIP_LEVEL]),
    axis=alt.Axis(values=[-CLIP_LEVEL, -0.5 * CLIP_LEVEL, 0, 0.5 * CLIP_LEVEL, CLIP_LEVEL], format=".1f"),
)

# Nearest-point selection for an interactive crosshair
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[t_f], empty=False)

# Main waveform: semi-transparent brand green with a vertical opacity gradient
waveform = (
    alt.Chart(env)
    .mark_area(
        interpolate="linear",
        color=alt.Gradient(
            gradient="linear",
            stops=[
                alt.GradientStop(color="rgba(0, 158, 115, 0.28)", offset=0),
                alt.GradientStop(color="rgba(0, 158, 115, 0.60)", offset=0.45),
                alt.GradientStop(color="rgba(0, 158, 115, 0.60)", offset=0.55),
                alt.GradientStop(color="rgba(0, 158, 115, 0.28)", offset=1),
            ],
            x1=0,
            x2=0,
            y1=0,
            y2=1,
        ),
        line=False,
    )
    .encode(x=x_enc, y=y_enc, y2=hi_f)
)

# Clipped bins overlaid in matte red
clipped_overlay = (
    alt.Chart(env)
    .mark_area(interpolate="linear", color=CLIP_COLOR, opacity=0.5, line=False)
    .encode(x=x_enc, y=y_enc, y2=hi_f)
    .transform_filter(alt.datum[CLIPPED])
)

# Zero baseline and full-scale clipping threshold lines
zero_line = (
    alt.Chart(pd.DataFrame({AMPLITUDE: [0.0]}))
    .mark_rule(strokeWidth=1.5, opacity=0.5, strokeDash=[6, 4], color=INK_SOFT)
    .encode(y=alt.Y(amp_f, type="quantitative"))
)
clip_lines = (
    alt.Chart(pd.DataFrame({AMPLITUDE: [-CLIP_LEVEL, CLIP_LEVEL]}))
    .mark_rule(strokeWidth=1, opacity=0.4, strokeDash=[3, 5], color=CLIP_COLOR)
    .encode(y=alt.Y(amp_f, type="quantitative"))
)

# Crosshair at the pointer, with an invisible point layer carrying the tooltip
crosshair = (
    alt.Chart(env)
    .mark_rule(strokeWidth=1, opacity=0.5, color=INK_SOFT)
    .encode(x=alt.X(t_f, type="quantitative"))
    .transform_filter(nearest)
)
hover = (
    alt.Chart(env)
    .mark_point(opacity=0)
    .encode(
        x=alt.X(t_f, type="quantitative"),
        y=alt.Y(hi_f, type="quantitative"),
        tooltip=[
            alt.Tooltip(t_f, type="quantitative", title=TIME, format=".3f"),
            alt.Tooltip(hi_f, type="quantitative", title=HIGH, format=".3f"),
            alt.Tooltip(lo_f, type="quantitative", title=LOW, format=".3f"),
        ],
    )
    .add_params(nearest)
)

chart = (
    alt.layer(waveform, clipped_overlay, zero_line, clip_lines, crosshair, hover)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "waveform-audio · python · altair · anyplot.ai",
            fontSize=16,
            subtitle="440 Hz tone with harmonics · attack–sustain–release envelope · clipped region highlighted",
            subtitleFontSize=10,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        gridColor=INK,
        gridOpacity=0.15,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK, subtitleColor=INK_MUTED)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.interactive().save(f"plot-{THEME}.html")
