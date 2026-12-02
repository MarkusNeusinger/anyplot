""" anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_raster,
    ggplot,
    ggsave,
    ggsize,
    guide_colorbar,
    labs,
    layer_tooltips,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells filling the plot), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Column constants
TIME = "time"  # role: time
PITCH_CLASS = "pitch_class"  # role: pitch_class
ENERGY = "energy"  # role: energy
PITCH_IDX = "pitch_idx"  # row position of each pitch class on the y axis

# Data — synthetic chromagram: C major → G major → A minor → F major
np.random.seed(42)
pitch_classes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_pitches = len(pitch_classes)
n_frames = 200
frame_duration = 0.05
time_seconds = np.arange(n_frames) * frame_duration

chroma = np.random.uniform(0.02, 0.10, (n_pitches, n_frames))

chords = {
    "C_major": [0, 4, 7],  # C, E, G
    "G_major": [7, 11, 2],  # G, B, D
    "A_minor": [9, 0, 4],  # A, C, E
    "F_major": [5, 9, 0],  # F, A, C
}

segments = [(0, 50, "C_major"), (50, 100, "G_major"), (100, 150, "A_minor"), (150, 200, "F_major")]

for start, end, chord_name in segments:
    root, third, fifth = chords[chord_name]
    chroma[root, start:end] += np.random.uniform(0.7, 0.95, end - start)
    chroma[third, start:end] += np.random.uniform(0.5, 0.75, end - start)
    chroma[fifth, start:end] += np.random.uniform(0.55, 0.8, end - start)

kernel = np.ones(5) / 5
for i in range(n_pitches):
    chroma[i] = np.convolve(chroma[i], kernel, mode="same")

chroma = chroma / chroma.max()

time_grid, pitch_grid = np.meshgrid(time_seconds, np.arange(n_pitches))
df = pd.DataFrame(
    {TIME: time_grid.ravel(), ENERGY: np.round(chroma.ravel(), 4), PITCH_CLASS: np.repeat(pitch_classes, n_frames)}
)

# Plot
df[PITCH_IDX] = pd.factorize(df[PITCH_CLASS])[0]
pitch_labels = df.drop_duplicates(PITCH_IDX).sort_values(PITCH_IDX)[PITCH_CLASS].tolist()
pitch_ticks = sorted(df[PITCH_IDX].unique().tolist())
time_ticks = [float(b) for b in np.arange(0, df[TIME].max() + 0.5, 1.0)]

title = "heatmap-chromagram · python · letsplot · anyplot.ai"
title_fontsize = round(16 * (67 / len(title))) if len(title) > 67 else 16

plot = (
    ggplot(df, aes(x=TIME, y=PITCH_IDX, fill=ENERGY))
    + geom_raster(tooltips=layer_tooltips().line(f"@{{{PITCH_CLASS}}} at @{{{TIME}}} s").line(f"Energy: @{{{ENERGY}}}"))
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)],
        guide=guide_colorbar(barwidth=14, barheight=170, nbin=256),
    )
    + scale_x_continuous(breaks=time_ticks, expand=[0, 0])
    + scale_y_continuous(breaks=pitch_ticks, labels=pitch_labels, expand=[0, 0])
    + coord_cartesian()
    + labs(
        title=title,
        subtitle="Chord progression: C maj → G maj → A min → F maj",
        x="Time (seconds)",
        y="Pitch Class",
        fill="Energy",
    )
    + theme(
        plot_title=element_text(size=title_fontsize, face="bold", color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT, face="italic"),
        axis_title_x=element_text(size=12, color=INK),
        axis_title_y=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=10, face="bold", color=INK),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        panel_grid=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[40, 30, 20, 20],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save — scale=4 produces 3200×1800 px from ggsize(800, 450)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
