"""anyplot.ai
waveform-audio: Audio Waveform Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_ribbon,
    geom_vline,
    ggplot,
    labs,
    scale_alpha_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per phase in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CHUNK_SIZE = 128  # samples per min/max bucket, at least one 220 Hz period (~100 samples) so no peak is dropped
ALPHA_RANGE = (0.85, 0.55)  # fill opacity from the first to the last phase
LABEL_Y = 0.9  # phase labels sit near the top of the normalized -1..1 range

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
AMPLITUDE = "Amplitude (normalized)"  # role: amplitude
PHASE = "Phase"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
np.random.seed(42)
sample_rate = 22050
duration = 1.5
num_samples = int(sample_rate * duration)
time = np.linspace(0, duration, num_samples)

fundamental = 220
signal = (
    0.6 * np.sin(2 * np.pi * fundamental * time)
    + 0.25 * np.sin(2 * np.pi * fundamental * 2 * time)
    + 0.1 * np.sin(2 * np.pi * fundamental * 3 * time)
    + 0.05 * np.sin(2 * np.pi * fundamental * 5 * time)
)

envelope = np.ones_like(time)
attack_end = int(0.05 * sample_rate)
sustain_end = int(1.1 * sample_rate)
envelope[:attack_end] = np.linspace(0, 1, attack_end)
envelope[sustain_end:] = np.linspace(1, 0, num_samples - sustain_end)

vibrato = 1.0 + 0.03 * np.sin(2 * np.pi * 5 * time)
noise = np.random.normal(0, 0.02, num_samples)
amplitude = np.clip((signal * envelope * vibrato) + noise, -1.0, 1.0)

phase = np.where(time < 0.05, "Attack", np.where(time < 1.1, "Sustain", "Release"))

df = pd.DataFrame({TIME: time, AMPLITUDE: amplitude, PHASE: phase})

# Plot: reads only df and the constants above
# Min/max envelope per bucket of samples keeps every peak and avoids aliasing
phases = df[PHASE].dropna().unique().tolist()
bucket = np.arange(len(df)) // CHUNK_SIZE
grouped = df.groupby(bucket)
env = pd.DataFrame(
    {
        "t": grouped[TIME].first(),
        "amp_min": grouped[AMPLITUDE].min(),
        "amp_max": grouped[AMPLITUDE].max(),
        "phase": pd.Categorical(grouped[PHASE].first(), categories=phases, ordered=True),
    }
)

phase_colors = dict(zip(phases, IMPRINT_PALETTE, strict=False))
phase_alphas = dict(zip(phases, np.linspace(*ALPHA_RANGE, len(phases)), strict=False))

# Phase spans taken from the data: where each phase starts and ends in time
starts = df.groupby(PHASE, sort=False)[TIME].min()
ends = df.groupby(PHASE, sort=False)[TIME].max()
boundaries = starts.iloc[1:].tolist()
centers = ((starts + ends) / 2).to_dict()

title = "waveform-audio · python · plotnine · anyplot.ai"

plot = (
    ggplot(env, aes(x="t"))
    + geom_ribbon(aes(ymin="amp_min", ymax="amp_max", fill="phase", alpha="phase"), show_legend=False)
    + scale_fill_manual(values=phase_colors, limits=phases)
    + scale_alpha_manual(values=phase_alphas, limits=phases)
    + geom_hline(yintercept=0, color=INK_MUTED, size=0.4, linetype="solid")
    + geom_vline(xintercept=boundaries, color=INK_SOFT, size=0.3, linetype="dashed", alpha=0.5)
    + labs(x=TIME, y=AMPLITUDE, title=title)
    + scale_x_continuous(
        breaks=np.arange(0, df[TIME].max() + 0.1, 0.25),
        labels=lambda lst: [f"{v:.2f}" for v in lst],
        expand=(0.01, 0.01),
    )
    + scale_y_continuous(limits=(-1.0, 1.0), breaks=np.arange(-1.0, 1.1, 0.25))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_line(color=INK_SOFT, size=0.5),
        axis_ticks_major_x=element_line(color=INK_SOFT, size=0.4),
        axis_ticks_major_y=element_blank(),
    )
)
for name, color in phase_colors.items():
    plot += annotate("text", x=centers[name], y=LABEL_Y, label=name, size=8, color=color, fontstyle="italic")

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
