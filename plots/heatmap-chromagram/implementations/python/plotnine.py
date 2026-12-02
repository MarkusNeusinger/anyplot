""" anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    geom_vline,
    ggplot,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_discrete,
    theme,
    theme_minimal,
)


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells filling the plot), low → high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: time
PITCH = "Pitch class"  # role: pitch_class
ENERGY = "Energy"  # role: energy
CHORD = "Chord"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("chroma.csv")
np.random.seed(42)
pitch_classes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_frames = 80
time_frames = np.linspace(0, 8.0, n_frames)

chroma = np.random.uniform(0.02, 0.15, (12, n_frames))

# C → G → Am → F progression: (first frame, end frame, sounding pitch classes, chord name)
chord_regions = [
    (0, 20, [0, 4, 7], "C maj"),
    (20, 40, [7, 11, 2], "G maj"),
    (40, 60, [9, 0, 4], "A min"),
    (60, 80, [5, 9, 0], "F maj"),
]
chord_per_frame = np.empty(n_frames, dtype=object)

for start, end, notes, name in chord_regions:
    chord_per_frame[start:end] = name
    for note in notes:
        chroma[note, start:end] += np.random.uniform(0.55, 0.85, end - start)
    for note in notes:
        harmonic = (note + 7) % 12
        chroma[harmonic, start:end] += np.random.uniform(0.1, 0.25, end - start)

chroma = chroma / chroma.max()

for boundary in [20, 40, 60]:
    first = max(0, boundary - 2)
    last = min(n_frames, boundary + 2)
    for col in range(first, last):
        blend = (col - first) / (last - first)
        chroma[:, col] = chroma[:, col] * (0.7 + 0.3 * blend)

time_idx, pitch_idx = np.meshgrid(np.arange(n_frames), np.arange(12))
df = pd.DataFrame(
    {
        TIME: time_frames[time_idx.ravel()],
        PITCH: pd.Categorical(
            [pitch_classes[i] for i in pitch_idx.ravel()], categories=pitch_classes[::-1], ordered=True
        ),
        ENERGY: chroma.ravel(),
        CHORD: chord_per_frame[time_idx.ravel()],
    }
)

# Plot: reads only df and the constants above
frames = df[[TIME, CHORD]].drop_duplicates(TIME)
frame_step = np.diff(np.sort(frames[TIME])).min()
spans = frames.groupby(CHORD, sort=False)[TIME].agg(["min", "max"])
chord_labels = pd.DataFrame(
    {
        TIME: (spans["min"] + spans["max"]) / 2,
        PITCH: df[PITCH].nunique() + 1,  # one row above the top pitch class
        CHORD: spans.index,
    }
)
boundary_times = (spans["min"].iloc[1:] - frame_step / 2).tolist()
title = "heatmap-chromagram · python · plotnine · anyplot.ai"

plot = (
    ggplot(df, aes(x=TIME, y=PITCH, fill=ENERGY))
    + geom_tile(width=frame_step, height=1)
    + geom_vline(xintercept=boundary_times, linetype="dashed", color=INK_SOFT, size=0.5)
    + geom_text(
        aes(x=TIME, y=PITCH, label=CHORD),
        data=chord_labels,
        inherit_aes=False,
        color=INK,
        size=5,
        fontweight="bold",
        va="center",
    )
    + scale_fill_gradientn(colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS])
    + scale_x_continuous(expand=(0, 0), breaks=np.arange(0, np.ceil(df[TIME].max()) + 1, 1.0))
    + scale_y_discrete(limits=df[PITCH].astype(str).unique().tolist()[::-1], expand=(0, 0, 0, 1.0))
    + labs(title=title, subtitle="Pitch class energy over time: C → G → Am → F chord progression")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(family="sans-serif", color=INK),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK, margin={"b": 4}),
        plot_subtitle=element_text(size=9, ha="center", color=INK_SOFT, margin={"b": 6}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 6}),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 4}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT, ha="right", margin={"r": 2}),
        axis_line=element_line(color=INK_SOFT),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_key_height=55,
        legend_key_width=12,
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        plot_margin=0.05,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
